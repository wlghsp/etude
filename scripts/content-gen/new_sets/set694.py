import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 694: 워크로드와 설정 실전 2 — envFrom 으로 들어오는 변수의 실제 이름, 이진 파일 ConfigMap(binaryData), create|apply 로 ConfigMap 갱신,
#   strategic patch 로 컨테이너 추가, apply 에서 replicas 를 뺄 때의 순서, 컨테이너 둘 중 하나에만 set env -c, set env --keys.
# 앞 세트와 겹침 점검(전체 k8s terminal 퀘스트 + 형제 645/666/682 와 646/647/653/654/667/670~672/683):
#  - envFrom 의 변수 이름: 487(prefix)·645(겹침 우선순위)·629(없는 CM)는 있어도, ConfigMap 키 이름이 그대로 환경 변수 이름이 되어
#    log-level 같은 키는 셸에서 $LOG_LEVEL 로 읽히지 않는다는 것(kubectl exec ... env 로 실제 이름 확인)은 없다.
#    (참고: 옛 버전은 이런 키를 건너뛰었지만 지금 클러스터는 그대로 가져온다)
#  - 이진 파일: 236/499/666 은 텍스트 파일·env-file·키 이름. 이진 파일이 data 가 아니라 binaryData 로 들어가는 것은 없다.
#  - ConfigMap 갱신: 236 은 "고치고 rollout restart"(내용 수정은 apply/edit). create 의 AlreadyExists 를 dry-run|apply 로 우회해
#    같은 오브젝트(uid 유지)를 갱신하는 것은 없다.
#  - 컨테이너 추가 patch: 19/484/647 은 값 하나·JSON patch. 목록을 이름 기준으로 합치는 strategic merge 로 컨테이너를 더하는 것은 없다
#    (667 은 kustomize 의 env 병합, 682/670 은 무관). managedFields 의 manager 로 patch 로 했는지 확인한다.
#  - replicas 빼기: 342/666 은 apply 의 diff·삭제 3-way. 파일에서 replicas 를 빼면 마지막 적용에 있던 필드라 1 로 돌아가는 함정과
#    last-applied 에서 빠졌는지 확인하는 것은 없다(666 은 "파일에서 지운 리소스"가 대상).
#  - 컨테이너 둘 중 하나: 375 는 로그·exec 의 -c, 487/500 은 set env 전체. 컨테이너를 고르는 set env -c 는 없다.
#  - set env --keys: 236 은 --from 전체, 500 은 --prefix. 일부 키만 고르기는 없다.
# 샌드박스: 세션 쿼터(pods 12)를 위해 Deployment 는 복제본 1~3개, 작업마다 정리한다. 이미지는 nginx·busybox.

K = 'kubectl -n "$NS"'
CLEAN = ('rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.bin /tmp/*.properties /tmp/uid /tmp/got; '
         + K + ' delete deployment web api shop worker --ignore-not-found --wait=false >/dev/null 2>&1; '
         + K + ' delete pod envdemo --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; '
         + K + ' delete configmap settings assets app-conf limits --ignore-not-found >/dev/null 2>&1')

b = SetBuilder(694, '워크로드와 설정 실전 2: envFrom 으로 들어오는 변수의 실제 이름, 이진 파일 ConfigMap, create 와 apply 로 ConfigMap 갱신, patch 로 컨테이너 추가, apply 에서 replicas 빼기, set env 로 컨테이너·키 고르기',
               'ConfigMap 키 이름이 그대로 환경 변수 이름이 되어 앱이 기대한 이름과 달라지는 일, 이진 파일이 ConfigMap 의 어느 필드에 들어가는지, 이미 있는 ConfigMap 을 지우지 않고 파일 내용으로 갱신하기, 이름으로 합쳐지는 patch 로 사이드카 컨테이너 더하기, 파일에서 replicas 를 뺄 때 값이 1 로 돌아가는 함정 피하기, 컨테이너가 둘인 Deployment 에서 한쪽에만 환경 변수 넣기, ConfigMap 에서 일부 키만 환경 변수로 가져오기를 직접 해 봅니다. 모든 작업은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 7, 40, '🧩',
               [{"title": "ConfigMap", "url": "https://kubernetes.io/docs/concepts/configuration/configmap/"},
                {"title": "kubectl patch", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/update-api-object-kubectl-patch/"},
                {"title": "Job", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"},
                {"title": "선언형 관리(apply)", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/"}], 694)

# 1
b.nt('앱이 찾는 이름으로 환경 변수 받기',
     'ConfigMap `settings` 의 값 세 개를 Pod `envdemo` 의 환경 변수로 쓰려고 합니다. 앱은 `LOG_LEVEL`(값 `debug`), `CACHE_TTL`(값 `60`), `MAX_CONN`(값 `20`) 이라는 이름으로 읽는데, 지금 Pod 안에서는 셸이 그 이름으로 값을 읽지 못합니다. Pod 안의 실제 환경 변수 이름을 확인하고 고쳐서, 새로 뜬 `envdemo` 안에서 세 변수가 모두 앱이 찾는 이름과 값으로 보이게 하세요. 값을 YAML 에 직접 적지 말고 ConfigMap 에서 가져와야 합니다.\n\nPod 정의는 `/tmp/envdemo.yaml` 에 있습니다. (Pod 가 뜰 때까지 `kubectl wait --for=condition=Ready pod/envdemo` 로 기다려 주세요.)',
     '`kubectl exec` 로 Pod 안에서 환경 변수 목록을 찍어 보세요. ConfigMap 의 키가 변수 이름으로 어떻게 나오는지 보입니다. 환경 변수는 컨테이너가 시작될 때 정해집니다.',
     'kubectl exec -n "$NS" envdemo -- env | sort   # log-level=debug, cache.ttl=60 처럼 키 이름 그대로 변수가 된다\nkubectl delete configmap settings -n "$NS"\nkubectl create configmap settings -n "$NS" --from-literal=LOG_LEVEL=debug --from-literal=CACHE_TTL=60 --from-literal=MAX_CONN=20\nkubectl delete pod envdemo -n "$NS" --grace-period=1\nkubectl apply -n "$NS" -f /tmp/envdemo.yaml\nkubectl wait -n "$NS" --for=condition=Ready pod/envdemo --timeout=60s\nkubectl exec -n "$NS" envdemo -- printenv LOG_LEVEL CACHE_TTL MAX_CONN\n\n# envFrom 은 ConfigMap 키 이름을 그대로 환경 변수 이름으로 쓴다. log-level 이나 cache.ttl 은 셸에서 $LOG_LEVEL 처럼 읽을 수 없다(옛 버전은 이런 키를 건너뛰었다).\n# 환경 변수는 컨테이너가 시작될 때 정해지므로 ConfigMap 을 고쳐도 Pod 를 다시 만들어야 반영된다.\n# (키를 그대로 두려면 Pod 의 env 에서 name 을 LOG_LEVEL 로 주고 configMapKeyRef.key 에 log-level 을 적는 방법도 된다)',
     CLEAN + '\n' + K + ' create configmap settings --from-literal=log-level=debug --from-literal=MAX_CONN=20 --from-literal=cache.ttl=60 >/dev/null\n'
     "cat > /tmp/envdemo.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: envdemo\nspec:\n  terminationGracePeriodSeconds: 1\n  containers:\n  - name: app\n    image: busybox\n    command: [\"sleep\", \"3600\"]\n    envFrom:\n    - configMapRef:\n        name: settings\nEOF\n"
     + K + ' apply -f /tmp/envdemo.yaml >/dev/null; ' + K + ' wait --for=condition=Ready pod/envdemo --timeout=60s >/dev/null 2>&1',
     [chk('Pod 가 실행 중이다', 'i=0; while [ "$(' + K + ' get pod envdemo -o jsonpath=\'{.status.phase}\' 2>/dev/null)" != Running ] && [ $i -lt 8 ]; do sleep 1; i=$((i+1)); done; [ "$(' + K + ' get pod envdemo -o jsonpath=\'{.status.phase}\')" = Running ]'),
      chk('Pod 안에서 세 변수가 제 값으로 보인다', 'ok=1; for p in LOG_LEVEL=debug CACHE_TTL=60 MAX_CONN=20; do [ "$(' + K + ' exec envdemo -- printenv "${p%%=*}" 2>/dev/null)" = "${p#*=}" ] || ok=0; done; [ $ok = 1 ]'),
      chk('값을 YAML 에 직접 적지 않았다', '[ -z "$(' + K + ' get pod envdemo -o jsonpath=\'{.spec.containers[0].env[*].value}\')" ] && ' + K + ' get configmap settings >/dev/null 2>&1')])
# 2
b.nt('이진 파일을 ConfigMap 에 담기',
     '`/tmp/logo.bin` 은 글자가 아닌 바이트가 섞인 이진 파일입니다. 이 파일을 `--from-file` 로 ConfigMap `assets` 에 담으세요(키는 기본값인 파일 이름 그대로). 그런 다음 ConfigMap 의 **어느 필드** 아래에 들어갔는지 읽어서 그 필드 이름만 `/tmp/field.txt` 에 저장하고, ConfigMap 에서 파일을 다시 꺼내 `/tmp/restored.bin` 으로 저장하세요. 꺼낸 파일은 원본과 한 바이트도 다르면 안 됩니다.',
     '`-o yaml` 로 ConfigMap 을 열어 보세요. 글자가 아닌 바이트는 YAML 에 그대로 적을 수 없어서 값이 인코딩된 채 다른 필드에 들어갑니다.',
     'kubectl create configmap assets -n "$NS" --from-file=/tmp/logo.bin\nkubectl get configmap assets -n "$NS" -o yaml   # data 가 아니라 binaryData 아래에 base64 로 들어 있다\necho binaryData > /tmp/field.txt\nkubectl get configmap assets -n "$NS" -o jsonpath=\'{.binaryData.logo\\.bin}\' | base64 -d > /tmp/restored.bin\ncmp /tmp/logo.bin /tmp/restored.bin\n\n# UTF-8 글자로 읽을 수 있는 파일은 data 에 글자 그대로, 그렇지 않은 파일은 binaryData 에 base64 로 저장된다.\n# 키 이름 규칙은 같고, data 와 binaryData 는 서로 같은 키를 가질 수 없다. 읽을 때는 base64 를 풀어야 원래 바이트가 나온다',
     CLEAN + '\n' + r"printf '\211PNG\r\n\032\n\000\001\377\376end' > /tmp/logo.bin",
     [chk('ConfigMap assets 가 있고 파일이 담겼다', K + ' get configmap assets -o jsonpath=\'{.binaryData.logo\\.bin}\' | grep -q .'),
      chk('담긴 내용을 풀면 원본과 같다', K + ' get configmap assets -o jsonpath=\'{.binaryData.logo\\.bin}\' | base64 -d > /tmp/got 2>/dev/null; cmp -s /tmp/got /tmp/logo.bin; r=$?; rm -f /tmp/got; [ $r = 0 ]'),
      chk('필드 이름을 저장했다', '[ -s /tmp/field.txt ] && [ "$(tr -d \' \\r\\n\' < /tmp/field.txt)" = binaryData ]'),
      chk('꺼낸 파일이 원본과 같다', '[ -s /tmp/restored.bin ] && cmp -s /tmp/restored.bin /tmp/logo.bin')])
# 3
b.nt('지우지 않고 파일 내용으로 갱신하기',
     'ConfigMap `app-conf` 는 `app.properties` 라는 키 하나를 가지고 있고, 이 ConfigMap 을 쓰는 Pod 들이 있다고 합시다. 로컬 파일 `/tmp/app.properties` 의 내용이 새로 바뀌었습니다. 같은 ConfigMap 을 **지우고 다시 만들지 않고** 새 파일 내용으로 갱신하세요. (`kubectl create configmap` 을 그대로 다시 실행하면 이미 있다는 오류가 납니다.)\n\n파일 자체는 고치지 마세요.',
     '`create` 는 YAML 을 출력만 하게 만들 수 있고, 그 YAML 은 `kubectl apply` 가 표준 입력으로 받을 수 있습니다.',
     'kubectl create configmap app-conf -n "$NS" --from-file=/tmp/app.properties --dry-run=client -o yaml | kubectl apply -n "$NS" -f -\nkubectl get configmap app-conf -n "$NS" -o jsonpath=\'{.data.app\\.properties}\'\n\n# --dry-run=client -o yaml 은 서버에 보내지 않고 YAML 만 만든다. 그것을 apply 에 넘기면 같은 오브젝트(uid 유지)가 파일 내용으로 갱신된다.\n# create 로 만든 오브젝트에 apply 하면 last-applied 가 없다는 경고가 한 번 나오지만 동작한다. kubectl replace -f - 도 같은 효과다(키 전체를 바꾼다)',
     CLEAN + '\n' + "printf 'mode=old\\nretries=3\\n' > /tmp/app.properties\n" + K + ' create configmap app-conf --from-file=/tmp/app.properties >/dev/null\n'
     + K + " get configmap app-conf -o jsonpath='{.metadata.uid}' > /tmp/uid\nprintf 'mode=new\\nretries=5\\n' > /tmp/app.properties",
     [chk('ConfigMap 내용이 새 파일과 같다', K + ' get configmap app-conf -o jsonpath=\'{.data.app\\.properties}\' > /tmp/got; cmp -s /tmp/got /tmp/app.properties; r=$?; rm -f /tmp/got; [ $r = 0 ]'),
      chk('파일 내용은 그대로다', 'grep -qx "mode=new" /tmp/app.properties && grep -qx "retries=5" /tmp/app.properties'),
      chk('지우고 다시 만든 것이 아니다', '[ -s /tmp/uid ] && [ "$(' + K + ' get configmap app-conf -o jsonpath=\'{.metadata.uid}\')" = "$(cat /tmp/uid)" ]')])
# 4
b.nt('patch 로 사이드카 컨테이너 더하기',
     'Deployment `web` 에는 컨테이너 `app`(nginx) 하나가 있습니다. 여기에 컨테이너 `logger`(이미지 `busybox`, 명령 `sleep 3600`)를 **`kubectl patch` 로** 하나 더 넣으세요. 기존 `app` 컨테이너는 그대로 남아 있어야 합니다.',
     '`--patch` 에 YAML 이나 JSON 으로 바꿀 부분만 쓰면 됩니다. 기본 patch 방식은 목록을 이름 기준으로 합칩니다. 목록 전체를 바꿔 버리는 방식과 헷갈리지 마세요.',
     "kubectl patch deployment web -n \"$NS\" --patch '{\"spec\":{\"template\":{\"spec\":{\"containers\":[{\"name\":\"logger\",\"image\":\"busybox\",\"command\":[\"sleep\",\"3600\"]}]}}}}'\nkubectl get deployment web -n \"$NS\" -o jsonpath='{.spec.template.spec.containers[*].name}'\n\n# 기본 patch(strategic merge)는 containers 를 name 으로 합친다: app 은 그대로 두고 logger 가 추가된다.\n# --type=merge 로 같은 내용을 보내면 containers 목록 전체가 교체돼 app 이 사라진다. JSON patch(--type=json, op: add, path: .../containers/-)도 끝에 추가할 수 있다",
     CLEAN + '\n' + "cat > /tmp/web.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: web\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: web\n  template:\n    metadata:\n      labels:\n        app: web\n    spec:\n      containers:\n      - name: app\n        image: nginx\nEOF\n" + K + ' apply -f /tmp/web.yaml >/dev/null',
     [chk('컨테이너가 두 개다', 'n=$(' + K + ' get deployment web -o jsonpath=\'{.spec.template.spec.containers[*].name}\'); [ "$(echo $n | wc -w | tr -d " ")" = 2 ] && echo " $n " | grep -q " app " && echo " $n " | grep -q " logger "'),
      chk('app 은 그대로 nginx 다', '[ "$(' + K + ' get deployment web -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="app")].image}\')" = nginx ]'),
      chk('logger 는 busybox 이고 sleep 으로 계속 돈다', '[ "$(' + K + ' get deployment web -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="logger")].image}\')" = busybox ] && ' + K + ' get deployment web -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="logger")].command} {.spec.template.spec.containers[?(@.name=="logger")].args}\' | grep -q sleep'),
      chk('patch 로 컨테이너를 추가한 기록이 남아 있다', K + ' get deployment web -o jsonpath=\'{.metadata.managedFields[?(@.manager=="kubectl-patch")].fieldsV1}\' | grep -q logger')])
# 5
b.nt('파일에서 replicas 를 빼고 개수 지키기',
     '`/tmp/api.yaml` 로 만든 Deployment `api` 가 있습니다(파일에는 `replicas: 2`). 부하 때문에 누군가 `kubectl scale` 로 **3개**로 늘려 뒀습니다. 앞으로 오토스케일러가 개수를 정할 예정이라, 파일에서 `replicas` 를 빼서 **같은 파일을 다시 apply 해도 개수를 건드리지 않게** 만들려 합니다. 파일을 고치고 apply 하되, 작업이 끝났을 때도 Deployment 는 여전히 3개를 원하는 상태여야 합니다.',
     'apply 는 "마지막으로 적용한 파일에는 있었는데 이번 파일에는 없는 필드"를 지웁니다. 지워진 필드는 기본값이 됩니다. 파일을 적용하는 일과 개수를 맞추는 일의 순서를 생각해 보세요.',
     "sed -i '/replicas:/d' /tmp/api.yaml\nkubectl apply -n \"$NS\" -f /tmp/api.yaml   # 마지막 적용에 있던 replicas 가 지워져 기본값 1 이 된다\nkubectl scale deployment api -n \"$NS\" --replicas=3   # scale 은 last-applied 를 건드리지 않는다\nkubectl get deployment api -n \"$NS\" -o jsonpath='{.spec.replicas}'\n\n# 파일에서 replicas 를 뺀 채 apply 하면 1 로 돌아간다. 그 뒤에 scale 하면 개수는 3 이고, last-applied 에 replicas 가 없으니 다음 apply 부터는 개수를 건드리지 않는다.\n# 순서를 거꾸로(scale 먼저, apply 나중) 하면 3 이 1 로 줄어든다",
     CLEAN + '\n' + "cat > /tmp/api.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: api\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: api\n  template:\n    metadata:\n      labels:\n        app: api\n    spec:\n      containers:\n      - name: api\n        image: nginx\nEOF\n"
     + K + ' apply -f /tmp/api.yaml >/dev/null && ' + K + ' scale deployment api --replicas=3 >/dev/null',
     [chk('파일에서 replicas 가 빠졌고 Deployment 정의는 남아 있다', 'grep -v "^[[:space:]]*#" /tmp/api.yaml | grep -q "name: api" && ! grep -v "^[[:space:]]*#" /tmp/api.yaml | grep -q "^[[:space:]]*replicas:"'),
      chk('Deployment 가 여전히 3개를 원한다', '[ "$(' + K + ' get deployment api -o jsonpath=\'{.spec.replicas}\')" = 3 ]'),
      chk('마지막으로 적용한 내용에도 replicas 가 없다(파일로 관리 중이다)', 'a=$(' + K + ' get deployment api -o jsonpath=\'{.metadata.annotations.kubectl\\.kubernetes\\.io/last-applied-configuration}\'); [ -n "$a" ] && ! echo "$a" | grep -q \'"replicas"\'')])
# 6
b.nt('컨테이너 둘 중 하나에만 환경 변수 넣기',
     'Deployment `shop` 의 Pod 에는 컨테이너가 둘 있습니다: `app` 과 `proxy`. `app` 컨테이너에만 `LOG_LEVEL=debug` 를 넣으세요. `proxy` 컨테이너는 아무것도 달라지면 안 됩니다(원래 가진 환경 변수가 그대로여야 합니다).',
     '`kubectl set env` 는 따로 지정하지 않으면 Pod 안의 모든 컨테이너에 적용합니다. 컨테이너를 고르는 옵션이 있습니다.',
     'kubectl set env deployment/shop -n "$NS" -c app LOG_LEVEL=debug\nkubectl get deployment shop -n "$NS" -o jsonpath=\'{range .spec.template.spec.containers[*]}{.name}: {.env[*].name}{"\\n"}{end}\'\n\n# -c(--containers)를 생략하면 기본값이 "*"(모든 컨테이너)라 proxy 에도 들어간다. 이름 하나나 쉼표로 여러 개를 고를 수 있다.\n# kubectl edit 나 patch 로 YAML 의 해당 컨테이너에만 넣어도 결과는 같다',
     CLEAN + '\n' + "cat > /tmp/shop.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: shop\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: shop\n  template:\n    metadata:\n      labels:\n        app: shop\n    spec:\n      containers:\n      - name: app\n        image: nginx\n      - name: proxy\n        image: busybox\n        command: [\"sleep\", \"3600\"]\n        env:\n        - name: MODE\n          value: relay\nEOF\n" + K + ' apply -f /tmp/shop.yaml >/dev/null',
     [chk('app 컨테이너에 LOG_LEVEL=debug 가 있다', '[ "$(' + K + ' get deployment shop -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="app")].env[?(@.name=="LOG_LEVEL")].value}\')" = debug ]'),
      chk('proxy 컨테이너는 원래 환경 변수만 가진다', '[ "$(' + K + ' get deployment shop -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="proxy")].env[*].name}\')" = MODE ] && [ "$(' + K + ' get deployment shop -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="proxy")].env[0].value}\')" = relay ]'),
      chk('컨테이너는 여전히 둘이다', '[ "$(' + K + ' get deployment shop -o jsonpath=\'{.spec.template.spec.containers[*].name}\' | wc -w | tr -d " ")" = 2 ]')])
# 7
b.nt('ConfigMap 에서 필요한 키만 환경 변수로',
     'ConfigMap `limits` 에는 키가 네 개(`DB_HOST`, `DB_PORT`, `ADMIN_NOTE`, `TMP_FLAG`) 있습니다. Deployment `worker` 의 컨테이너 환경 변수로 **`DB_HOST` 와 `DB_PORT` 두 개만** ConfigMap 에서 가져오게 하세요. 값을 YAML 에 복사해 적지 말고, ConfigMap 을 참조하는 형태여야 하며 `envFrom` 으로 통째로 가져오면 안 됩니다.',
     '`kubectl set env` 의 `--from` 으로 가져올 때 일부 키만 고르는 옵션이 있습니다. `kubectl set env --help` 를 읽어 보세요.',
     'kubectl set env deployment/worker -n "$NS" --from=configmap/limits --keys=DB_HOST,DB_PORT\nkubectl get deployment worker -n "$NS" -o jsonpath=\'{range .spec.template.spec.containers[0].env[*]}{.name} <- {.valueFrom.configMapKeyRef.name}/{.valueFrom.configMapKeyRef.key}{"\\n"}{end}\'\n\n# --from=configmap/이름 만 쓰면 모든 키가 환경 변수가 된다. --keys 로 고른 키만 configMapKeyRef 로 들어간다.\n# 직접 YAML 의 env 에 name/valueFrom.configMapKeyRef 를 두 개 적어도 같은 결과다',
     CLEAN + '\n' + K + ' create configmap limits --from-literal=DB_HOST=db.example.com --from-literal=DB_PORT=3306 --from-literal=ADMIN_NOTE=hello --from-literal=TMP_FLAG=on >/dev/null\n'
     + K + ' create deployment worker --image=nginx --replicas=1 >/dev/null',
     [chk('DB_HOST 와 DB_PORT 가 ConfigMap 을 참조한다', 'e=$(' + K + r""" get deployment worker -o jsonpath='{range .spec.template.spec.containers[0].env[*]}{.name}={.valueFrom.configMapKeyRef.name}/{.valueFrom.configMapKeyRef.key}{"\n"}{end}'); echo "$e" | grep -qx 'DB_HOST=limits/DB_HOST' && echo "$e" | grep -qx 'DB_PORT=limits/DB_PORT'"""),
      chk('환경 변수는 그 두 개뿐이다', '[ "$(' + K + r""" get deployment worker -o jsonpath='{range .spec.template.spec.containers[0].env[*]}{.name}{"\n"}{end}' | wc -l | tr -d ' ')" = 2 ]"""),
      chk('envFrom 으로 통째로 가져오지 않았다', '[ -z "$(' + K + ' get deployment worker -o jsonpath=\'{.spec.template.spec.containers[0].envFrom}\')" ]')])
# 8
b.choice('끝난 Job 의 이미지를 바꿔 apply 하면', 'Job `report` 를 YAML 로 만들어 한 번 끝까지 실행했습니다. 그 YAML 에서 컨테이너 이미지(`spec.template.spec.containers[].image`)만 새 버전으로 고쳐서 `kubectl apply` 하면 어떻게 될까요?', 'Deployment 는 템플릿을 바꾸면 롤링 업데이트를 하지만 Job 은 한 번 하고 끝나는 일입니다. 이미 만들어진 Pod 와 Job 의 관계를 생각해 보세요.',
         ['끝난 Job 이 새 이미지로 다시 실행된다', '거부된다. 지우고 새로 만들어야 한다', '이미지 값만 바뀌고 끝난 Pod 는 그대로 남는다', '새 이미지로 Pod 가 하나 더 생겨 Job 이 이어진다'], 1,
         'Job 의 `spec.template` 은 만든 뒤에 바꿀 수 없습니다(`field is immutable`). Job 은 같은 일을 한 번 완료하는 오브젝트라 실행 중간에 일을 바꾸는 것을 허용하지 않습니다. 다른 이미지로 다시 돌리려면 옛 Job 을 지우고 고친 YAML 로 새로 만듭니다(또는 CronJob 이 매번 새 Job 을 만들게 합니다).')
# 9
b.fill('ConfigMap 의 이진 값 꺼내기', 'ConfigMap `assets` 의 `binaryData` 에 들어 있는 `logo.bin` 값을 원래 바이트로 되돌려 파일로 저장합니다. 파이프 뒤 빈칸에 들어갈 명령을 고르세요.', 'ConfigMap API 가 돌려주는 이진 값은 글자만으로 표현된 상태입니다. 되돌리는 방향의 명령이 필요합니다.',
       "kubectl get configmap assets -o jsonpath='{.binaryData.logo\\.bin}' | {0} > restored.bin", ['base64 -d', 'base64', 'cat', 'xxd -r', 'tr -d "\\n"'], [0],
       '`binaryData` 의 값은 base64 로 인코딩돼 있어서 `base64 -d`(decode)로 풀어야 원래 바이트가 나옵니다. `base64` 만 쓰면 한 번 더 인코딩되고, `cat` 은 그대로 내보내며, `xxd -r` 는 16진수 덤프를 되돌리는 명령이라 맞지 않습니다.')
# 10
b.order('실패한 Job 을 고쳐서 다시 돌리기', 'Job `report` 가 이미지 이름 오타로 실패했습니다. 먼저 실패 원인을 읽는 것으로 시작합니다. 파일(`report.yaml`)은 옛 Job 을 지우기 전에 고쳐 두고, 새 Job 을 만든 뒤 마지막으로 끝났는지 확인합니다.', '바꿀 수 없는 필드를 바꿔야 할 때의 일반적인 흐름을 떠올려 보세요.',
         ['kubectl delete job report 로 옛 Job 을 지운다', 'kubectl wait 로 Job 이 complete 될 때까지 기다린다', 'kubectl describe job report 로 실패 원인을 읽는다', 'kubectl apply -f report.yaml 로 새 Job 을 만든다', 'report.yaml 의 이미지 이름을 고친다'], [2, 4, 0, 3, 1],
         '원인(이미지 이름 오타)을 먼저 읽고, 파일을 고친 다음, Job 의 `spec.template` 은 바꿀 수 없으니 옛 Job 을 지우고 고친 파일로 새로 만듭니다. 마지막으로 `kubectl wait --for=condition=complete` 로 끝까지 확인합니다.')

if __name__ == '__main__':
    preview(b)
