import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 682: 워크로드와 설정 — 바꿀 수 없는 Secret 과 이름 갈아끼우기, 막힌 StatefulSet 순서 풀기, 다시 만들어도 남는 볼륨, Pod 고정 이름으로 부르기, 폴더째 ConfigMap(binaryData), CronJob Replace.
# 비교한 기존 세트(DB 의 k8s 터미널 전체 + set645~677 파일)와 새로움:
#  1 바꿀 수 없는 Secret 만들기: 487 은 ConfigMap immutable(만들기만). 여기는 Secret + 서버가 값 변경을 거부하는지까지 본다 (YAML immutable 필드는 create secret 플래그가 없다).
#  2 Secret 이름 갈아끼우기(rotation): 236/487/645/666 은 Secret 만들기·주입·타입. 새 이름 immutable Secret 을 만들고 Deployment 참조를 바꿔 롤아웃해 실제 Pod 값이 바뀐 것까지 본다.
#  3 막힌 StatefulSet(OrderedReady): 497 은 Parallel/partition, 26·489 는 만들기/볼륨. 앞 Pod 가 Ready 가 아니면 뒤 Pod 가 아예 안 생기는 것을 읽고, 템플릿을 고치고 Pod 를 지워야 풀리는 것을 겪는다.
#  4 다시 만들어도 남는 볼륨: 489 는 PVC 이름·템플릿을 읽는다. 여기는 같은 이름 Pod 가 새로 뜨고(UID 가 다르다) 같은 볼륨의 파일이 남는 것을 직접 본다.
#  5 Pod 고정 이름으로 부르기: 348/653 은 일반·헤드리스 Service 와 Pod 하나 고르기. 여기는 StatefulSet 의 `pod.서비스` DNS 로 특정 번호 Pod 의 응답을 받는다.
#  6 폴더째 ConfigMap: 236/499/666 은 파일 하나·env-file·키 이름 바꾸기. 폴더를 통째로, 텍스트가 아닌 파일이 binaryData 로 가는 것까지.
#  7 CronJob Replace: 489 는 Forbid(건너뛰기), 499·233 은 이력·시간대·suspend. 겹칠 때 옛 실행을 갈아치우는 Replace 를 dry-run 생성기에서 시작해 파일로 적용.
# 이미지는 busybox 만 쓴다(Pod 는 sleep 하나). 학습자 셸의 기본 네임스페이스는 $NS 이고 setup/체크는 -n "$NS" 를 붙인다.

K = 'kubectl -n "$NS"'
CLEAN = ("rm -rf /tmp/lab /tmp/conf /tmp/*.txt /tmp/*.yaml; "
         + K + " delete sts,svc,deploy,cronjob -l lab=s682 --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete pvc -l lab=s682 --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete secret api-key-v1 api-key-v2 --ignore-not-found >/dev/null 2>&1; "
         + K + " delete cm appconf --ignore-not-found >/dev/null 2>&1; "
         + K + " delete cronjob nightly --ignore-not-found --wait=false >/dev/null 2>&1; true")

V1 = """cat <<'EOF' | kubectl -n "$NS" apply -f - >/dev/null
apiVersion: v1
kind: Secret
metadata:
  name: api-key-v1
  labels: {lab: s682}
type: Opaque
immutable: true
stringData:
  token: old-111
EOF"""

API = """cat <<'EOF' | kubectl -n "$NS" apply -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
  labels: {lab: s682}
spec:
  replicas: 1
  selector:
    matchLabels: {app: api}
  template:
    metadata:
      labels: {app: api, lab: s682}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: api
        image: busybox
        command: ["sh", "-c", "sleep 3600"]
        env:
        - name: TOKEN
          valueFrom:
            secretKeyRef: {name: api-key-v1, key: token}
EOF"""

ORD = """cat <<'EOF' | kubectl -n "$NS" apply -f - >/dev/null
apiVersion: v1
kind: Service
metadata:
  name: ord
  labels: {lab: s682}
spec:
  clusterIP: None
  selector: {app: ord}
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: ord
  labels: {lab: s682}
spec:
  serviceName: ord
  replicas: 3
  selector:
    matchLabels: {app: ord}
  template:
    metadata:
      labels: {app: ord, lab: s682}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox
        command: ["sh", "-c", "touch /tmp/ready; sleep 3600"]
        readinessProbe:
          exec:
            command: ["cat", "/tmp/redy"]
          periodSeconds: 2
EOF
kubectl -n "$NS" get sts ord -o jsonpath='{.metadata.uid}' > /tmp/ord-uid.txt"""

KEEP = """cat <<'EOF' | kubectl -n "$NS" apply -f - >/dev/null
apiVersion: v1
kind: Service
metadata:
  name: keep
  labels: {lab: s682}
spec:
  clusterIP: None
  selector: {app: keep}
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: keep
  labels: {lab: s682}
spec:
  serviceName: keep
  replicas: 2
  podManagementPolicy: Parallel
  selector:
    matchLabels: {app: keep}
  template:
    metadata:
      labels: {app: keep, lab: s682}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox
        command: ["sh", "-c", "echo $POD_UID >> /data/boots; sleep 3600"]
        env:
        - name: POD_UID
          valueFrom:
            fieldRef: {fieldPath: metadata.uid}
        volumeMounts:
        - {name: data, mountPath: /data}
  volumeClaimTemplates:
  - metadata:
      name: data
      labels: {lab: s682}
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 16Mi
EOF"""

DNS = """TOK=t$(date +%s)$$
cat <<'EOF' | sed "s/__TOK__/$TOK/" | kubectl -n "$NS" apply -f - >/dev/null
apiVersion: v1
kind: Service
metadata:
  name: dns-hl
  labels: {lab: s682}
spec:
  clusterIP: None
  selector: {app: dns}
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: dns
  labels: {lab: s682}
spec:
  serviceName: dns-hl
  replicas: 2
  podManagementPolicy: Parallel
  selector:
    matchLabels: {app: dns}
  template:
    metadata:
      labels: {app: dns, lab: s682}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: web
        image: busybox
        env:
        - name: TOKEN
          value: __TOK__
        command:
        - sh
        - -c
        - |
          mkdir -p /www
          echo "$(hostname) $TOKEN" > /www/index.html
          exec httpd -f -p 80 -h /www
        readinessProbe:
          httpGet: {path: /, port: 80}
          periodSeconds: 2
EOF"""

CONF = ("mkdir -p /tmp/conf/old && cd /tmp/conf && printf 'level=debug\\n' > app.properties && printf 'hello\\n' > motd.txt && "
        "printf '\\377\\376\\000\\001' > logo.bin && printf 'x\\n' > old/skip.txt")

SECRET_OK = lambda name: K + " get secret " + name + " -o jsonpath='{.immutable}'"

b = SetBuilder(682, '워크로드와 설정 손연습: 바꿀 수 없는 Secret 갈아끼우기, 막힌 StatefulSet 풀기, 다시 만들어도 남는 볼륨, Pod 고정 이름, 폴더째 ConfigMap, CronJob Replace',
               '운영에서 설정과 상태를 다룰 때 부딪히는 장면을 직접 겪어 봅니다. 한 번 만들면 못 바꾸는 Secret 을 새 이름으로 갈아끼우기, 앞 Pod 가 준비되지 않아 멈춘 StatefulSet 순서 풀기, Pod 를 다시 만들어도 같은 이름과 볼륨이 돌아오는 것 확인, Pod 고정 이름으로 특정 번호에 접속, 폴더를 통째로 ConfigMap 으로 만들 때 텍스트가 아닌 파일의 처리, 겹친 실행을 갈아치우는 CronJob 을 다룹니다.',
               'k8s', 'k8s', 7, 232, '🧩',
               [{"title": "Secret (immutable)", "url": "https://kubernetes.io/docs/concepts/configuration/secret/#secret-immutable"},
                {"title": "StatefulSet", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/"},
                {"title": "ConfigMap", "url": "https://kubernetes.io/docs/concepts/configuration/configmap/"},
                {"title": "CronJob", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/"}], 2)

# 1
b.nt('바꿀 수 없는 Secret 만들기',
     'API 키를 담은 Secret `api-key-v1` 을 만드세요. 키 `token`, 값 `abc123` 이고, **만든 뒤에는 값을 고칠 수 없도록 잠가** 둬야 합니다. 실수로 값이 바뀌는 사고를 막기 위해서입니다.',
     '`kubectl create secret` 에는 잠그는 옵션이 없습니다. Secret 오브젝트의 최상위 필드 하나로 정하니 YAML 이나 patch 로 다뤄 보세요.',
     "cat > /tmp/s.yaml <<'EOF'\napiVersion: v1\nkind: Secret\nmetadata:\n  name: api-key-v1\ntype: Opaque\nimmutable: true\nstringData:\n  token: abc123\nEOF\nkubectl apply -f /tmp/s.yaml\n# 값을 고쳐 보면 서버가 거부한다\nkubectl patch secret api-key-v1 -p '{\"stringData\":{\"token\":\"zzz\"}}'\n\n# immutable: true 는 한 번 켜면 끌 수 없다. 값이 바뀌어 모든 Pod 가 한꺼번에 영향받는 사고를 막고 kubelet 의 감시 부담도 줄인다",
     CLEAN, [chk('Secret 이 있고 값이 맞다', '[ "$(' + K + ' get secret api-key-v1 -o jsonpath=\'{.data.token}\' | base64 -d)" = abc123 ]'),
             chk('값을 못 바꾸게 잠겨 있다', '[ "$(' + SECRET_OK('api-key-v1') + ')" = true ]'),
             chk('값을 바꾸려 하면 서버가 거부한다', K + ' get secret api-key-v1 >/dev/null && ! ' + K + ' patch secret api-key-v1 --dry-run=server -p \'{"stringData":{"token":"zzz"}}\' >/dev/null 2>&1')])
# 2
b.nt('Secret 을 새 이름으로 갈아끼우기',
     'Deployment `api` 가 잠긴(immutable) Secret `api-key-v1` 의 `token` 을 환경변수 `TOKEN` 으로 쓰고 있습니다. 키가 유출되어 **새 값 `new-222`** 로 바꿔야 합니다. 잠긴 Secret 은 고칠 수 없으니:\n\n- 새 Secret `api-key-v2` 를 만들고(역시 잠가 두세요, 키 이름 `token`)\n- Deployment 가 새 Secret 을 가리키게 바꿔 새 Pod 로 갈아끼우세요.\n\n값을 Deployment 에 직접 적으면 안 됩니다. 롤아웃이 끝날 때까지 기다린 뒤 마치세요.',
     '값은 새 Secret 에만 두고, Deployment 는 이름으로 참조합니다. Pod 템플릿이 바뀌면 롤아웃이 저절로 일어납니다.',
     "cat > /tmp/v2.yaml <<'EOF'\napiVersion: v1\nkind: Secret\nmetadata:\n  name: api-key-v2\ntype: Opaque\nimmutable: true\nstringData:\n  token: new-222\nEOF\nkubectl apply -f /tmp/v2.yaml\nkubectl patch deploy api --type json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/env/0/valueFrom/secretKeyRef/name\",\"value\":\"api-key-v2\"}]'\nkubectl rollout status deploy/api --timeout=90s\nkubectl exec deploy/api -- printenv TOKEN\n\n# 값이 아니라 이름을 바꾸는 방식이라 되돌릴 때도 이름만 되돌리면 된다. 새 값이 확인된 뒤 v1 을 지운다",
     CLEAN + "\n" + V1 + "\n" + API,
     [chk('새 Secret 에 새 값이 있고 잠겨 있다', '[ "$(' + K + ' get secret api-key-v2 -o jsonpath=\'{.data.token}\' | base64 -d)" = new-222 ] && [ "$(' + SECRET_OK('api-key-v2') + ')" = true ]'),
      chk('Deployment 는 새 Secret 을 이름으로 참조하고 값을 직접 적지 않았다', 's=$(' + K + ' get deploy api -o jsonpath=\'{.spec.template.spec}\'); echo "$s" | grep -q api-key-v2 && ! echo "$s" | grep -q api-key-v1 && ! echo "$s" | grep -q new-222'),
      chk('롤아웃이 끝났다', '[ "$(' + K + ' get deploy api -o jsonpath=\'{.status.updatedReplicas}/{.status.readyReplicas}/{.status.replicas}\')" = 1/1/1 ]'),
      chk('돌고 있는 Pod 가 새 값을 쓴다', 'out=$(for p in $(' + K + ' get pods -l app=api --no-headers | awk \'$3=="Running"{print $1}\'); do ' + K + ' exec $p -- printenv TOKEN 2>/dev/null; done | sort -u); [ "$out" = new-222 ]')])
# 3
b.nt('앞 Pod 때문에 멈춘 StatefulSet 풀기',
     'StatefulSet `ord` 는 복제본이 3개인데 Pod 가 `ord-0` 하나뿐이고 준비(READY)되지 않았습니다. 원인을 찾아 **세 Pod 모두 준비 상태**가 되게 고치세요.\n\n- 컨테이너는 시작하며 `/tmp/ready` 파일을 만듭니다.\n- StatefulSet 을 지우고 다시 만들면 안 됩니다. 고쳐서 살려야 합니다.\n- 점검(readinessProbe)은 남겨 두세요.',
     '기본 순서(OrderedReady)에서는 앞 번호가 준비돼야 다음 번호를 만듭니다. 이벤트에서 점검 실패 이유를 읽고, 템플릿을 고친 뒤에도 멈춘 Pod 는 스스로 바뀌지 않는다는 점을 기억하세요.',
     "kubectl get pods -l app=ord\nkubectl describe pod ord-0 | tail -8\nkubectl patch sts ord --type json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/readinessProbe/exec/command/1\",\"value\":\"/tmp/ready\"}]'\nkubectl delete pod ord-0\nkubectl wait --for=jsonpath='{.status.readyReplicas}'=3 sts/ord --timeout=120s\nkubectl get pods -l app=ord\n\n# 점검이 읽는 파일 이름이 틀려 ord-0 이 영원히 Ready 가 아니고, OrderedReady 라서 ord-1·ord-2 는 만들어지지도 않는다. 템플릿을 고쳐도 이미 멈춘 ord-0 은 지워야 새 템플릿으로 다시 뜬다",
     CLEAN + "\n" + ORD,
     [chk('세 Pod 가 모두 준비됐다', '[ "$(' + K + ' get sts ord -o jsonpath=\'{.status.readyReplicas}\')" = 3 ]'),
      chk('지우지 않고 원래 StatefulSet 을 고쳤다', '[ -s /tmp/ord-uid.txt ] && [ "$(' + K + ' get sts ord -o jsonpath=\'{.metadata.uid}\')" = "$(cat /tmp/ord-uid.txt)" ]'),
      chk('점검(readinessProbe)이 남아 있고 올바르다', K + ' get sts ord -o jsonpath=\'{.spec.template.spec.containers[0].readinessProbe}\' | grep -q "/tmp/ready"')])
# 4
b.nt('Pod 를 다시 만들어도 남는 볼륨',
     'StatefulSet `keep` 의 Pod `keep-1` 에는 전용 볼륨이 `/data` 에 붙어 있습니다(컨테이너는 시작할 때마다 `/data/boots` 에 자기 Pod 의 UID 를 한 줄 덧붙입니다). 두 Pod 가 준비될 때까지 기다린 뒤:\n\n1. `keep-1` 의 `/data/note` 에 `kept` 를 쓰고\n2. **`keep-1` 을 다시 만들게 하세요**(지우거나, 개수를 줄였다 늘리는 어느 쪽이든).\n3. 다시 준비되면 같은 이름 `keep-1` 이 그 파일을 그대로 가지고 있어야 합니다.',
     '컨트롤러가 같은 이름으로 Pod 를 다시 만들 때 PVC 는 어떻게 되는지 떠올려 보세요. 확인은 `exec` 로 파일을 읽으면 됩니다.',
     "kubectl wait --for=condition=ready pod/keep-0 pod/keep-1 --timeout=90s\nkubectl exec keep-1 -- sh -c 'echo kept > /data/note'\nsleep 10\nkubectl delete pod keep-1\nsleep 3\nkubectl wait --for=condition=ready pod/keep-1 --timeout=90s\nkubectl exec keep-1 -- cat /data/note\nkubectl exec keep-1 -- cat /data/boots\n\n# Pod 는 새것(UID 가 다르다)이지만 이름과 PVC(data-keep-1)는 그대로라 파일이 남고, boots 에는 UID 가 두 줄 쌓인다",
     CLEAN + "\n" + KEEP,
     [chk('keep-1 이 준비돼 있다', '[ "$(' + K + ' get pod keep-1 -o jsonpath=\'{.status.containerStatuses[0].ready}\')" = true ]'),
      chk('쓴 파일이 그대로 남아 있다', '[ "$(' + K + ' exec keep-1 -- cat /data/note 2>/dev/null)" = kept ]'),
      chk('keep-1 은 keep-0 보다 한참 뒤에 만들어진 Pod 다', 'e() { date -u -D "%Y-%m-%dT%H:%M:%SZ" -d "$(' + K + ' get pod $1 -o jsonpath=\'{.metadata.creationTimestamp}\')" +%s; }; a=$(e keep-0); c=$(e keep-1); [ -n "$a" ] && [ -n "$c" ] && [ $((c - a)) -ge 10 ]'),
      chk('keep-1 은 새로 만들어진 Pod 다', 'n=$(' + K + ' exec keep-1 -- sort -u /data/boots 2>/dev/null | wc -l); [ "$n" -ge 2 ] && [ "$(' + K + ' exec keep-1 -- tail -n 1 /data/boots)" = "$(' + K + ' get pod keep-1 -o jsonpath=\'{.metadata.uid}\')" ]')])
# 5
b.nt('Pod 번호를 골라 이름으로 부르기',
     'StatefulSet `dns` 의 Pod 들은 헤드리스 Service `dns-hl` 아래에서 웹 서버를 띄웁니다. 각 Pod 는 자기 **이름과 토큰**을 한 줄로 응답합니다.\n\nPod 가 준비될 때까지 기다린 뒤, 클러스터 안의 임시 Pod 에서 **`dns-1` 만을 지정하는 이름**으로 요청해 응답 본문을 `/tmp/page.txt` 에 저장하세요. (Pod IP 를 직접 쓰지 말고 이름으로)',
     '`Pod이름.서비스이름` 형태가 Pod 하나를 가리키는 고정 주소입니다. 임시 Pod 는 `kubectl run` 에 응답을 받고 지워지는 옵션을 붙여 쓰세요.',
     "kubectl wait --for=condition=ready pod/dns-0 pod/dns-1 --timeout=90s\nkubectl run c --rm -i --restart=Never --image=busybox -- wget -qO- http://dns-1.dns-hl > /tmp/page.txt\ncat /tmp/page.txt\n\n# dns-1.dns-hl 은 헤드리스 Service 가 주는 Pod 별 DNS 이름이다. Pod 를 다시 만들어 IP 가 바뀌어도 이름은 같다. 일반 Service 이름이면 어느 Pod 가 받을지 모른다",
     CLEAN + "\n" + DNS,
     [chk('응답 파일이 있다', '[ -s /tmp/page.txt ]'),
      chk('dns-1 이 직접 보낸 응답이다', 'tok=$(' + K + ' get sts dns -o jsonpath=\'{.spec.template.spec.containers[0].env[0].value}\'); [ -n "$tok" ] && grep -qx "dns-1 $tok" /tmp/page.txt'),
      chk('다른 Pod 의 응답은 섞이지 않았다', '! grep -q "dns-0" /tmp/page.txt')])
# 6
b.nt('폴더째 ConfigMap 으로 만들기',
     '`/tmp/conf` 폴더에 설정 파일이 모여 있습니다(텍스트 파일 둘, 텍스트가 아닌 파일 하나, 하위 폴더 하나). 이 **폴더 안의 파일들을 한 번에** ConfigMap `appconf` 로 만드세요. 파일 이름이 키가 됩니다. 만든 뒤 `kubectl get cm appconf -o yaml` 로 파일마다 어느 칸에 들어갔는지 보세요.',
     '파일 하나씩 옵션을 반복하지 않고, 폴더 경로를 한 번 줄 수 있습니다. 하위 폴더는 알아서 건너뜁니다.',
     "ls -R /tmp/conf\nkubectl create configmap appconf --from-file=/tmp/conf\nkubectl get cm appconf -o yaml\n\n# 텍스트 파일은 data, UTF-8 이 아닌 바이너리는 binaryData(base64) 로 들어가고 하위 폴더 old 는 키가 되지 않는다. 파일 이름이 키라서 Pod 에 볼륨으로 붙이면 같은 이름 파일이 생긴다",
     CLEAN + "\n" + CONF,
     [chk('텍스트 파일이 data 에 들어 있다', '[ "$(' + K + ' get cm appconf -o jsonpath=\'{.data.app\\.properties}\')" = "$(cat /tmp/conf/app.properties)" ] && [ "$(' + K + ' get cm appconf -o jsonpath=\'{.data.motd\\.txt}\')" = "$(cat /tmp/conf/motd.txt)" ]'),
      chk('바이너리 파일이 원본 그대로 들어 있다', '[ "$(' + K + ' get cm appconf -o jsonpath=\'{.binaryData.logo\\.bin}\')" = "$(base64 < /tmp/conf/logo.bin | tr -d \'\\n\')" ]'),
      chk('하위 폴더는 키가 되지 않았다', '! ' + K + ' get cm appconf -o yaml | grep -qi skip')])
# 7
b.nt('겹치면 옛 실행을 갈아치우는 CronJob',
     '오래 걸릴 수 있는 작업은 다음 실행 시각이 와도 앞 실행이 안 끝났을 수 있습니다. 이럴 때 **새 실행이 옛 실행을 멈추고 대신 도는** 방식의 CronJob `nightly` 를 만드세요.\n\n- 먼저 생성기로 뼈대를 **`/tmp/nightly.yaml`** 에 만들고(실제로는 만들지 않고 출력만), 파일을 고쳐 적용합니다.\n- 이미지 `busybox`, 일정 `0 3 * * *`, 명령 `sh -c "sleep 600"`\n- 지금은 돌지 않게 **일시 중지** 상태로 두세요.',
     '`kubectl create cronjob` 에 실제 생성 없이 YAML 만 내는 옵션이 있습니다. 겹침 처리 방식은 `spec` 바로 아래의 정책 필드입니다.',
     "kubectl create cronjob nightly --image=busybox --schedule='0 3 * * *' --dry-run=client -o yaml -- sh -c 'sleep 600' > /tmp/nightly.yaml\nsed -i 's/^spec:/spec:\\n  concurrencyPolicy: Replace\\n  suspend: true/' /tmp/nightly.yaml\nkubectl apply -f /tmp/nightly.yaml\nkubectl get cronjob nightly\n\n# 정책: Allow(겹쳐 실행, 기본) / Forbid(새 실행을 건너뜀) / Replace(옛 Job 을 지우고 새로 실행). 최신 상태가 중요한 작업은 Replace",
     CLEAN,
     [chk('파일을 만들어 적용했다', '[ -s /tmp/nightly.yaml ] && grep -q "^kind: CronJob" /tmp/nightly.yaml && grep -q "concurrencyPolicy: Replace" /tmp/nightly.yaml'),
      chk('겹칠 때 옛 실행을 갈아치운다', '[ "$(' + K + ' get cronjob nightly -o jsonpath=\'{.spec.concurrencyPolicy}\')" = Replace ]'),
      chk('지금은 멈춰 있고 일정이 맞다', '[ "$(' + K + ' get cronjob nightly -o jsonpath=\'{.spec.suspend}|{.spec.schedule}\')" = "true|0 3 * * *" ]'),
      chk('파일이 클러스터에 적용된 것과 같다', K + ' diff -f /tmp/nightly.yaml >/dev/null 2>&1'),
      chk('이미지와 명령이 맞다', K + ' get cronjob nightly -o jsonpath=\'{.spec.jobTemplate.spec.template.spec.containers[0].image} {.spec.jobTemplate.spec.template.spec.containers[0].command}\' | grep -q "busybox" && ' + K + ' get cronjob nightly -o jsonpath=\'{.spec.jobTemplate.spec.template.spec.containers[0].command}\' | grep -q "sleep 600"')])
# 8
b.choice('잠긴 Secret 의 값을 바꿔야 할 때', '`immutable: true` 인 Secret 의 값이 유출되어 새 값으로 바꿔야 합니다. 서비스를 이어 가며 안전하게 바꾸는 방법으로 알맞은 것은?', '잠긴 오브젝트는 수정이 아니라 교체의 대상입니다. 무엇을 바꿔야 Pod 가 새 값을 받는지 생각해 보세요.',
         ['새 이름으로 Secret 을 만들고 Deployment 의 참조 이름을 바꿔 롤아웃한다', 'kubectl edit 로 값을 고친 뒤 rollout restart 로 Pod 를 다시 띄운다', 'immutable 을 false 로 되돌려 값을 고친 다음 다시 true 로 잠근다', '같은 이름과 새 값으로 kubectl apply 를 다시 실행한다'], 0,
         '`immutable: true` 는 한 번 켜면 끌 수 없고 값도 고칠 수 없어, edit·apply·플래그 되돌리기는 모두 서버가 거부합니다. 새 이름의 Secret 을 만들고 참조 이름을 바꾸면 템플릿이 달라져 롤아웃이 일어나고, 문제가 있으면 이름만 되돌리면 됩니다.')
# 9
b.fill('줄일 때 사라지는 Pod', 'StatefulSet `db` 가 복제본 3개(`db-0`, `db-1`, `db-2`)입니다. `kubectl scale sts db --replicas=1` 을 하면 Pod 는 어떤 번호부터 지워질까요? 알맞은 말을 고르세요.', '만들 때의 순서와 줄일 때의 순서를 비교해 보세요.',
       '번호가 {0} 것부터 지워진다', ['가장 큰', '가장 작은', '가장 오래 준비된', '임의의'], [0],
       'StatefulSet 은 만들 때 0번부터, 줄이거나 지울 때는 큰 번호부터 하나씩 처리합니다(OrderedReady 기준). 그래서 `db-0` 이 가장 마지막까지 남습니다. 줄어든 Pod 의 PVC 는 지워지지 않고 남아, 다시 늘리면 같은 볼륨이 붙습니다.')
# 10
b.order('Secret 값 교체 순서', '잠긴 Secret 의 값을 서비스 중단 없이 바꾸려 합니다. 문제가 생기면 되돌릴 길을 남기는 순서로 놓으세요. (옛 Secret 은 새 값이 확인된 뒤에 지웁니다)', '되돌릴 길을 언제까지 남겨 둘지 생각해 보세요.',
         ['새 Pod 가 새 값으로 떴는지 확인한다', '옛 Secret(v1)을 지운다', '새 이름(v2)으로 새 값의 Secret 을 만든다', 'Deployment 가 참조하는 Secret 이름을 v2 로 바꿔 롤아웃한다'], [2, 3, 0, 1],
         '새 Secret 을 먼저 만들어 두고, 참조를 바꿔 롤아웃하며, 새 Pod 가 정상인지 확인한 뒤에야 옛 Secret 을 지웁니다. 확인 전에 지우면 문제가 생겼을 때 이름만 되돌리는 방법을 쓸 수 없습니다.')

if __name__ == '__main__':
    preview(b)
