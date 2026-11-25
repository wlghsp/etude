import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 730: k8s 롤아웃·Pod 스펙·Kustomize·ConfigMap 응용 6 — 업데이트 때만 쿼터에 막히는 Deployment, 따옴표 없는 값이 거부되는 매니페스트,
# 실패하면 되돌리는 배포 스크립트, 생성기의 files·envs, images 로 이름까지 바꾸기, overlay 에서 볼륨·마운트·환경 변수 함께 빼기, 1MiB 를 넘는 ConfigMap.
# 단원 63(롤아웃·Pod 스펙·Kustomize·ConfigMap)의 퀴즈 주제(롤링 업데이트, ConfigMap 주입, Kustomize)를 손으로 해 보는 세트. 이미지 받기는 기다리지 않는다(busybox·nginx 는 이미 쓰는 이미지).
# 앞 세트와 겹치지 않는 근거 (모두 DB 의 terminal 제목과 set64*~72* 파일의 제목·본문을 대조했다):
#  1. 업데이트 도중에만 쿼터에 걸림 — 345(막힌 업데이트 세어 보기·maxSurge 패치)·683(퍼센트 막힘 세기)·351/714/725(평상시 쿼터)와 달리, 평상시엔 쿼터에 딱 맞고 surge Pod 한 개가 들어갈 자리가 없어서 멈춘다.
#  2. 따옴표 없는 숫자·true·on 값 거부 — 671(서버 dry-run 으로 드러나는 규칙)·672(selector 불일치)·645(base64)와 달리 YAML 타입 때문에 파싱 단계에서 거부된다.
#  3. 실패하면 되돌리는 배포 스크립트 — 639(helm --atomic)와 같은 발상이지만 kubectl 의 rollout status 종료 코드와 --timeout 으로 직접 짠다. 290(순서 퀴즈)은 순서만 묻는다.
#  4. 생성기 files 키 이름 바꾸기·envs — 482(literals)·647(secretGenerator)·667(behavior·generatorOptions)에 없다.
#  5. images 의 newName, 이름 표기가 달라 안 걸리는 이미지, initContainers·CronJob — 482/647 은 태그만 바꾼다.
#  6. overlay 에서 볼륨·마운트·환경 변수 항목 빼기 — 703(리소스·컨테이너·어노테이션 빼기)와 달리 목록 항목 세 군데를 함께 지워야 한다(마운트만 남으면 거부).
#  7. 1MiB 를 넘는 ConfigMap — 694(binaryData 이진 파일)·666/682(from-file 키·폴더)와 달리 크기 한도를 압축으로 피하는 흐름.
# 샌드박스 한계: 쿼터(pods=12)가 있는 네임스페이스라 1번은 Pod 12개를 띄운다(작은 requests/limits). 비특권·네임스페이스 권한만으로 충분하다.

K = 'kubectl -n "$NS"'
# 앞 문제가 남긴 것을 모두 치운다(Pod 가 쿼터를 쥐고 있지 않도록 사라질 때까지 잠깐 기다린다)
CLEAN = ("rm -rf /tmp/app /tmp/*.yaml /tmp/*.txt /tmp/*.sh /tmp/*.gz /tmp/.want* /tmp/.web.uid /tmp/.batch.uid /tmp/.tok /tmp/.md5* /tmp/.big* /tmp/.out* /tmp/.app2 /tmp/.chk*; "
         + K + " delete deploy,cronjob,job,sts,ds,svc,pod --all --wait=false >/dev/null 2>&1; "
         + 'for x in $(' + K + ' get cm -o name 2>/dev/null | grep -v kube-root-ca.crt); do ' + K + ' delete "$x" --wait=false >/dev/null 2>&1; done; '
         + K + " wait --for=delete pod --all --timeout=60s >/dev/null 2>&1; true")

# 컨테이너 환경 변수를 이름=값 줄로 (Deployment 이름, 컨테이너 번호)
ENVLINES = lambda d, i=0: K + f" get deploy {d} -o jsonpath='{{range .spec.template.spec.containers[{i}].env[*]}}{{.name}}={{.value}}{{\"\\n\"}}{{end}}'"
ENVV = lambda d, n: ENVLINES(d) + f" | sed -n 's/^{n}=//p'"
# 스크립트에서 실제로 실행되는 줄만 (주석 줄·줄 끝 주석·echo 줄 제외)
BODY = lambda f: f"grep -v '^[[:space:]]*#' {f} | sed 's/[[:space:]]#.*$//' | grep -v '^[[:space:]]*echo'"
DEPLOYED = lambda d, n=1: f'[ "$({K} get deploy {d} -o jsonpath=\'{{.status.availableReplicas}}\')" = {n} ]'

b = SetBuilder(730, 'k8s 롤아웃·Pod 스펙·Kustomize·ConfigMap 응용 6: 업데이트 때만 막히는 쿼터, 따옴표 없는 값, 되돌리는 배포 스크립트, 생성기 files·envs, images 이름 바꾸기, 볼륨·환경 변수 빼기, 1MiB 넘는 ConfigMap',
               '평소엔 멀쩡한데 업데이트할 때만 쿼터에 걸려 멈추는 Deployment, 숫자·true·on 이 따옴표 없이 적혀 거부되는 매니페스트, 롤아웃이 실패하면 스스로 되돌리고 실패로 끝나는 배포 스크립트, kustomize 생성기의 files(키 이름 바꾸기)와 envs, images 로 레지스트리 주소까지 바꾸고 표기가 달라 빠지는 이미지 찾기, overlay 에서 볼륨·마운트·환경 변수를 함께 빼기, 1MiB 를 넘는 설정 파일을 ConfigMap 으로 싣기를 직접 해 봅니다.',
               'k8s', 'k8s', 63, 90, '🧩',
               [{"title": "Deployment 롤링 업데이트", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-update-deployment"}, {"title": "리소스 쿼터", "url": "https://kubernetes.io/docs/concepts/policy/resource-quotas/"}, {"title": "kubectl rollout status", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout/kubectl_rollout_status/"}, {"title": "ConfigMap", "url": "https://kubernetes.io/docs/concepts/configuration/configmap/"}, {"title": "Kustomize 로 선언형 관리", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/"}], 730)

# ---------- 1. 업데이트 도중에만 쿼터에 막히는 Deployment ----------
WEB = """cat > /tmp/web.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 4
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sleep", "3600"]
        env:
        - name: RELEASE
          value: v1
        resources:
          requests: {cpu: 10m, memory: 16Mi}
          limits: {cpu: 50m, memory: 32Mi}
EOF"""
BATCH = """cat > /tmp/batch.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: batch
spec:
  replicas: REPL
  selector:
    matchLabels:
      app: batch
  template:
    metadata:
      labels:
        app: batch
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sleep", "3600"]
        resources:
          requests: {cpu: 10m, memory: 16Mi}
          limits: {cpu: 50m, memory: 32Mi}
EOF"""
S1 = (CLEAN + "\n" + WEB + "\n" + BATCH + "\n"
      # 쿼터의 Pod 한도에서 web(4개)을 뺀 나머지를 batch 가 쓴다. 평소에는 한도에 딱 맞다
      + 'P=$(' + K + " get quota etude-quota -o jsonpath='{.spec.hard.pods}' 2>/dev/null); [ -n \"$P\" ] || P=12\n"
      + 'sed -i "s/REPL/$((P-4))/" /tmp/batch.yaml\n'
      + K + " apply -f /tmp/web.yaml -f /tmp/batch.yaml >/dev/null\n"
      + K + " rollout status deploy/web --timeout=100s >/dev/null\n"
      + K + " rollout status deploy/batch --timeout=100s >/dev/null\n"
      + K + " get deploy web -o jsonpath='{.metadata.uid}' > /tmp/.web.uid\n"
      + K + " get deploy batch -o jsonpath='{.metadata.uid} {.metadata.generation}' > /tmp/.batch.uid\n"
      + "sed -i 's/value: v1/value: v2/' /tmp/web.yaml\n"
      + K + " apply -f /tmp/web.yaml >/dev/null\n"
      # 새 ReplicaSet 이 Pod 를 만들지 못하는 상태(ReplicaFailure)가 생길 때까지 기다린다
      + 'i=0; while [ $i -lt 40 ]; do ' + K + " get rs -l app=web -o jsonpath='{.items[*].status.conditions[*].type}' | grep -q ReplicaFailure && break; i=$((i+1)); sleep 1; done; true")
QUOTA_PODS = K + " get quota etude-quota -o jsonpath='{.spec.hard.pods}'"
GET_D = lambda path: K + f" get deploy web -o jsonpath='{path}'"
b.nt('평소엔 멀쩡한데 업데이트만 하면 멈추는 Deployment',
     'Deployment `web`(`/tmp/web.yaml`, Pod 4개)은 같은 네임스페이스의 Deployment `batch` 와 함께 Pod 를 정상적으로 띄워 두고 있었습니다. 어제 `web` 의 환경 변수 `RELEASE` 를 `v1` 에서 `v2` 로 올렸는데, **업데이트가 끝나지 않고 멈췄습니다.** 새 Pod 는 하나도 생기지 않았고, 이미지나 설정에는 잘못이 없습니다.\n\n이유를 찾아 **`web` 의 replicas 와 `batch` 는 그대로 둔 채** 업데이트가 끝나게 하세요. `web` 은 지우지 말고 고치세요. 끝나면 `web` 의 모든 Pod 가 `v2` 로 교체돼 준비된 상태여야 하고, 전부 내렸다가 올리는 방식(`Recreate`)은 서비스가 끊기니 쓰지 않습니다. (롤아웃이 끝날 때까지 기다리세요. 쿼터 사용량이 갱신되는 데 몇 초씩 걸려 1분 가까이 걸릴 수 있습니다.)',
     'Pod 를 만드는 쪽(ReplicaSet)의 상태·이벤트에 이유가 적혀 있습니다. 업데이트 중에는 평소보다 Pod 가 잠깐 더 많아질 수 있는 규칙이 있는지 보세요. 고친 뒤에는 롤아웃이 끝날 때까지 기다리세요.',
     "kubectl get rs -l app=web\nkubectl get rs -l app=web -o jsonpath='{.items[*].status.conditions[*].message}'   # exceeded quota: ... pods=12\nkubectl describe quota\nkubectl patch deploy web --type merge -p '{\"spec\":{\"strategy\":{\"rollingUpdate\":{\"maxSurge\":0,\"maxUnavailable\":1}}}}'\nkubectl rollout status deploy/web --timeout=150s\n\n# web 4개 + batch 8개 = 12개가 쿼터(12)를 꽉 채우고 있어, 업데이트의 maxSurge 로 더 만들 새 Pod 한 개가 들어갈 자리가 없다.\n# 그래서 새 Pod 가 하나도 안 생기고, maxUnavailable 이 0 이라 옛 Pod 도 못 내린다. maxSurge 를 0 으로, maxUnavailable 을 1 이상으로 하면 옛 Pod 를 내린 자리에 새 Pod 를 만든다",
     S1, [chk('web 을 지우지 않고 그대로 고쳤다', '[ -s /tmp/.web.uid ] && [ "$(' + GET_D('{.metadata.uid}') + ')" = "$(cat /tmp/.web.uid)" ]'),
          chk('web 의 replicas 는 그대로고 batch 도 건드리지 않았다', '[ "$(' + GET_D('{.spec.replicas}') + ')" = 4 ] && [ -s /tmp/.batch.uid ] && [ "$(' + K + " get deploy batch -o jsonpath='{.metadata.uid} {.metadata.generation}')\" = \"$(cat /tmp/.batch.uid)\" ] && [ \"$(" + K + " get deploy batch -o jsonpath='{.spec.replicas}')\" = \"$(( $(" + QUOTA_PODS + ') - 4 ))" ]'),
          chk('올리려던 값이 적용된 채다', '[ "$(' + ENVV('web', 'RELEASE') + ')" = v2 ]'),
          chk('옛 Pod 를 한꺼번에 내리는 방식이 아니고 더 띄울 자리를 요구하지 않는다', '[ "$(' + GET_D('{.spec.strategy.type}') + ')" = RollingUpdate ] && ms=$(' + GET_D('{.spec.strategy.rollingUpdate.maxSurge}') + '); mu=$(' + GET_D('{.spec.strategy.rollingUpdate.maxUnavailable}') + '); ok=0; case "$ms" in 0|0%) ok=1;; esac; case "$mu" in 0|0%|"") ;; *) ok=1;; esac; [ $ok = 1 ]'),
          chk('모든 Pod 가 새 설정으로 교체돼 준비됐다', 'r=$(' + GET_D('{.spec.replicas}') + '); [ -n "$r" ] && [ "$(' + GET_D('{.status.updatedReplicas}') + ')" = "$r" ] && [ "$(' + GET_D('{.status.availableReplicas}') + ')" = "$r" ] && [ "$(' + GET_D('{.status.replicas}') + ')" = "$r" ] && [ "$(' + GET_D('{.status.observedGeneration}') + ')" = "$(' + GET_D('{.metadata.generation}') + ')" ]')])

# ---------- 2. 따옴표 없는 값 ----------
APPY = """cat > /tmp/app.yaml <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-conf
data:
  PORT: $P
  DEBUG: true
  VERSION: $V
  ZIP: $Z
  REGION: seoul-$R
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 1
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sleep", "3600"]
        envFrom:
        - configMapRef:
            name: app-conf
        env:
        - name: MODE
          value: on
        - name: WORKERS
          value: $W
EOF"""
S2 = (CLEAN + "\n"
      + "P=$(awk 'BEGIN{srand(); print 8000+int(rand()*1000)}'); V=\"1.$(awk 'BEGIN{srand(); print 1+int(rand()*8)}')0\"; Z=$(awk 'BEGIN{srand(); printf \"0%04d\", 1000+int(rand()*8999)}'); R=$(date +%s%N | tail -c 6); W=$(awk 'BEGIN{srand(); print 2+int(rand()*7)}')\n"
      + APPY + "\n"
      + 'printf "PORT=%s\\nDEBUG=true\\nVERSION=%s\\nZIP=%s\\nREGION=seoul-%s\\n" "$P" "$V" "$Z" "$R" > /tmp/.want-cm\n'
      + 'printf "MODE=on\\nWORKERS=%s\\n" "$W" > /tmp/.want-env\n')
CMLINES = K + " get cm app-conf -o go-template='{{range $k,$v := .data}}{{$k}}={{$v}}{{\"\\n\"}}{{end}}'"
b.nt('따옴표가 없어서 거부되는 설정 파일',
     '`/tmp/app.yaml` 에 ConfigMap `app-conf` 와 이를 쓰는 Deployment `web` 이 한 파일로 들어 있습니다. `kubectl apply -f /tmp/app.yaml` 을 하면 **"cannot unmarshal ... of type string"** 이라며 거부됩니다. 파일에 적힌 값들은 앱이 **글자 그대로** 받아야 합니다(숫자나 true 로 해석되면 안 됩니다).\n\n**파일을 고쳐서** apply 하세요. 값은 파일에 적힌 그대로의 글자여야 하고, ConfigMap 은 여전히 Deployment 가 `envFrom` 으로 가져다 써야 합니다. 끝나면 `web` Pod 가 떠서 준비돼야 합니다.',
     '오류 메시지가 어느 필드의 어떤 타입이 맞지 않는지 알려 줍니다. YAML 은 따옴표가 없으면 값의 모양을 보고 숫자·참거짓 같은 타입으로 해석합니다. 오류는 한 번에 하나씩 나올 수 있으니 고치고 다시 적용하며 확인하세요.',
     "kubectl apply -f /tmp/app.yaml        # cannot unmarshal number into ... of type string\ncat /tmp/app.yaml\n# 숫자(8123, 1.30, 01234)와 true, on 이 따옴표 없이 적혀 있다. 값 전부를 큰따옴표로 감싼다\nsed -i -E 's/^(  (PORT|DEBUG|VERSION|ZIP): )(.*)$/\\1\"\\3\"/; s/^(          value: )(.*)$/\\1\"\\2\"/' /tmp/app.yaml\ncat /tmp/app.yaml\nkubectl apply -f /tmp/app.yaml\nkubectl rollout status deploy/web --timeout=60s\n\n# ConfigMap 의 data 값과 환경 변수 value 는 문자열이어야 한다. 따옴표 없는 8080 은 숫자, true·on 은 참거짓으로 읽혀 거부된다. 01234 도 숫자라서 따옴표로 감싸야 앞의 0 이 남는다",
     S2, [chk('파일이 이제 서버에서 거부되지 않는다', K + ' apply -f /tmp/app.yaml --dry-run=server >/dev/null 2>&1'),
          chk('ConfigMap 값이 파일에 적힌 글자 그대로다', 'while read -r l; do ' + CMLINES + ' | grep -qxF -- "$l" || exit 1; done < /tmp/.want-cm; [ -s /tmp/.want-cm ]'),
          chk('환경 변수 값이 파일에 적힌 글자 그대로다', 'while read -r l; do ' + ENVLINES('web') + ' | grep -qxF -- "$l" || exit 1; done < /tmp/.want-env; [ -s /tmp/.want-env ]'),
          chk('Deployment 가 ConfigMap 을 envFrom 으로 가져다 쓴다', '[ "$(' + K + " get deploy web -o jsonpath='{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}')\" = app-conf ]"),
          chk('web Pod 가 준비됐다', DEPLOYED('web'))])

# ---------- 3. 실패하면 되돌리는 배포 스크립트 ----------
APP3 = """cat > /tmp/app.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: app
spec:
  replicas: 1
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: app
  template:
    metadata:
      labels:
        app: app
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sleep", "3600"]
        env:
        - name: APP_COLOR
          value: blue
        readinessProbe:
          exec:
            command: ["sh", "-c", "case \\"$APP_COLOR\\" in crash*|bad-*) exit 1;; esac"]
          periodSeconds: 1
EOF"""
S3 = CLEAN + "\n" + APP3 + "\n" + K + " apply -f /tmp/app.yaml >/dev/null\n" + K + " rollout status deploy/app --timeout=100s >/dev/null; true"
b.nt('실패하면 스스로 되돌아가는 배포 스크립트: kubectl 로 직접',
     'Deployment `app`(`/tmp/app.yaml`)은 환경 변수 `APP_COLOR` 값으로 동작을 정합니다. 이 앱은 `crash` 같은 몇몇 값이면 컨테이너는 뜨지만 **준비(Ready) 상태가 되지 못합니다.** helm 같은 도구 없이 **kubectl 명령만으로** 배포 스크립트 `/tmp/deploy.sh` 를 만드세요.\n\n- `bash /tmp/deploy.sh 값` 은 `APP_COLOR` 를 그 값으로 바꾸고 **롤아웃이 끝나길 기다립니다.** 기다리는 최대 시간은 환경 변수 `TIMEOUT`(초 단위 숫자, 없으면 60)입니다.\n- 제때 끝나면 **성공(종료 코드 0)**으로 끝납니다.\n- 제때 끝나지 않으면 **이전 상태로 되돌리고 실패(0 이 아닌 종료 코드)**로 끝납니다. 되돌리는 명령을 내린 뒤에는 따로 기다리지 않고 바로 끝내도 됩니다. 되돌린 뒤 `app` 은 바꾸기 전의 값으로 정상이어야 합니다.\n\n(채점은 짧은 `TIMEOUT` 으로 스크립트를 돌려 보고, `crash` 가 아닌 값으로도 시험합니다. `TIMEOUT` 보다 오래 기다리거나, 값 이름을 보고 미리 판단하거나, 정해진 시간만큼 `sleep` 하는 방식은 안 됩니다.)',
     '롤아웃이 끝났는지 확인해 주는 kubectl 명령이 있고, 그 명령은 제한 시간 옵션과 종료 코드로 결과를 알려 줍니다. 되돌리는 명령도 rollout 아래에 있습니다. 환경 변수 `TIMEOUT` 이 없을 때의 기본값은 셸의 `${변수:-기본값}` 문법으로 줄 수 있습니다.',
     "cat > /tmp/deploy.sh <<'EOF'\nkubectl set env deploy/app APP_COLOR=\"$1\"\nif ! kubectl rollout status deploy/app --timeout=\"${TIMEOUT:-60}s\"; then\n  kubectl rollout undo deploy/app\n  exit 1\nfi\nEOF\nbash /tmp/deploy.sh green; echo \"exit=$?\"\nTIMEOUT=3 bash /tmp/deploy.sh crash; echo \"exit=$?\"\nkubectl get deploy app -o jsonpath='{.spec.template.spec.containers[0].env}'\n\n# rollout status 는 제때 끝나지 않으면 0 이 아닌 코드로 끝난다. 그 코드로 되돌릴지 정한다. 되돌린 뒤에는 실패로 끝나야 배포 도구가 알아챈다",
     S3, [chk('스크립트가 있다', '[ -s /tmp/deploy.sh ]'),
          *joined('/tmp/deploy.sh', [chk('시간만 재는 대기(sleep)에 기대지 않는다', '! ' + BODY('/tmp/deploy.sh') + ' | grep -Eq "(^|[;&|[:space:]])sleep[[:space:]]"')]),
          chk('정상 값이면 성공으로 끝나고 그 값이 적용된다', 't=g$(date +%s%N | tail -c 9); echo "$t" > /tmp/.tok; TIMEOUT=10 bash /tmp/deploy.sh "$t" >/dev/null 2>&1; [ $? = 0 ] && [ "$(' + ENVV('app', 'APP_COLOR') + ')" = "$t" ]'),
          chk('준비되지 못하는 값이면 TIMEOUT 만큼만 기다리고 실패로 끝난다', 'b=bad-$(date +%s%N | tail -c 7); s=$(date +%s); TIMEOUT=2 bash /tmp/deploy.sh "$b" >/dev/null 2>&1; rc=$?; e=$(( $(date +%s) - s )); [ $rc != 0 ] && [ $e -le 5 ]'),
          chk('실패한 뒤 바꾸기 전의 값으로 돌아와 정상이다', '[ -s /tmp/.tok ] && [ "$(' + ENVV('app', 'APP_COLOR') + ')" = "$(cat /tmp/.tok)" ] && ' + K + ' rollout status deploy/app --timeout=10s >/dev/null 2>&1')])

# ---------- 4. 생성기 files·envs ----------
S4 = (CLEAN + "\nmkdir -p /tmp/app\n"
      + "tok=$(date +%s%N | tail -c 7)\n"
      + "cat > /tmp/app/app.env <<EOF\nLOG_LEVEL=info\nREGION=seoul-$tok\nCACHE_MB=64\nEOF\n"
      + "cat > /tmp/app/site.conf <<EOF\nserver {\n  listen 8080;\n  # build $tok\n  location / { return 200 ok; }\n}\nEOF\n"
      + """cat > /tmp/app/deployment.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 1
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sleep", "3600"]
        envFrom:
        - configMapRef:
            name: web-env
        volumeMounts:
        - name: conf
          mountPath: /etc/web
      volumes:
      - name: conf
        configMap:
          name: web-files
EOF
printf 'resources:\\n- deployment.yaml\\n' > /tmp/app/kustomization.yaml
cd /tmp/app && md5sum app.env site.conf deployment.yaml > /tmp/.md5""")
REND4 = 'kubectl kustomize /tmp/app'
CMNAME = lambda p: REND4 + " | awk '/^  name: " + p + "(-[^ ]*)?$/{print $2}' | head -n 1"
b.nt('파일에서 설정을 만들어 키 이름 바꾸기',
     '`/tmp/app` 의 `deployment.yaml` 은 ConfigMap `web-env` 를 환경 변수로(`envFrom`), ConfigMap `web-files` 를 `/etc/web` 폴더로 마운트합니다. 그런데 이 ConfigMap 들은 아직 어디서도 만들어지지 않습니다.\n\n`kustomization.yaml` 에 생성기를 적어서 두 ConfigMap 을 **파일에서 만들고**, 적용하세요.\n\n- `web-env`: `app.env`(`KEY=값` 줄들)의 **줄마다 키 하나**가 되게 합니다.\n- `web-files`: `site.conf` 파일 내용이 들어가되, 키 이름은 파일 이름 대신 **`default.conf`** 여야 합니다.\n\n`app.env`·`site.conf`·`deployment.yaml` 은 고치지 마세요. 끝나면 `web` Pod 가 떠서 준비돼야 합니다.',
     'kustomization 의 configMapGenerator 는 literals 말고도 파일에서 읽는 항목이 둘 있습니다. 하나는 KEY=값 파일을 키마다 펼치고, 다른 하나는 파일 하나를 키 하나로 담는데 `키=파일경로` 모양으로 키 이름을 정할 수 있습니다. 먼저 `kubectl kustomize` 로 결과를 보세요.',
     "cd /tmp/app\ncat >> kustomization.yaml <<'EOF'\nconfigMapGenerator:\n- name: web-env\n  envs:\n  - app.env\n- name: web-files\n  files:\n  - default.conf=site.conf\nEOF\nkubectl kustomize .\nkubectl apply -k .\nkubectl rollout status deploy/web --timeout=60s\n\n# envs 는 KEY=값 파일을 키별로 펼치고, files 는 파일 내용을 키 하나로 담는다(키=경로 로 키 이름을 바꾼다). 이름 뒤에 해시가 붙고 Deployment 의 참조는 kustomize 가 알아서 고쳐 준다",
     S4, [chk('kustomization 이 오류 없이 변환된다', REND4 + ' >/dev/null 2>&1'),
          chk('고치지 말라던 파일은 그대로다', 'cd /tmp/app && [ -s /tmp/.md5 ] && md5sum -c /tmp/.md5 >/dev/null 2>&1'),
          chk('환경 변수용 ConfigMap 이 app.env 의 줄마다 키 하나로 만들어졌다', 'n=$(' + CMNAME('web-env') + '); [ -n "$n" ] && while read -r l; do ' + K + ' get cm "$n" -o go-template=\'{{range $k,$v := .data}}{{$k}}={{$v}}{{"\\n"}}{{end}}\' | grep -qxF -- "$l" || exit 1; done < /tmp/app/app.env'),
          chk('파일용 ConfigMap 에 default.conf 키로 site.conf 내용이 들어갔다', 'n=$(' + CMNAME('web-files') + '); [ -n "$n" ] && [ "$(' + K + ' get cm "$n" -o go-template=\'{{index .data "default.conf"}}\' | md5sum | cut -c1-32)" = "$(md5sum < /tmp/app/site.conf | cut -c1-32)" ] && [ "$(' + K + ' get cm "$n" -o go-template=\'{{len .data}}\')" = 1 ]'),
          chk('값을 손으로 옮겨 적지 않고 파일에서 읽는다', 'rm -rf /tmp/.app2; cp -r /tmp/app /tmp/.app2 && echo "EXTRA_KEY=zz$(date +%s)" >> /tmp/.app2/app.env && echo "# changed $(date +%s)" >> /tmp/.app2/site.conf && o=$(kubectl kustomize /tmp/.app2) && echo "$o" | grep -q " EXTRA_KEY: " && echo "$o" | grep -q "# changed"; r=$?; rm -rf /tmp/.app2; [ $r = 0 ]'),
          chk('Deployment 가 만들어진 ConfigMap 을 가리키고 준비됐다', 'e=$(' + K + " get deploy web -o jsonpath='{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}'); v=$(" + K + " get deploy web -o jsonpath='{.spec.template.spec.volumes[0].configMap.name}'); [ \"$e\" = \"$(" + CMNAME('web-env') + ')" ] && [ "$v" = "$(' + CMNAME('web-files') + ')" ] && ' + DEPLOYED('web'))])

# ---------- 5. images 로 이름까지 바꾸기 ----------
S5 = (CLEAN + "\nmkdir -p /tmp/app/base /tmp/app/overlay\n"
      + """cat > /tmp/app/base/deployment.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 1
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      initContainers:
      - name: wait
        image: busybox:1.35
        command: ["sh", "-c", "echo ready"]
      containers:
      - name: app
        image: nginx:1.25
      - name: logger
        image: docker.io/library/busybox:1.35
        command: ["sleep", "3600"]
EOF
cat > /tmp/app/base/cronjob.yaml <<'EOF'
apiVersion: batch/v1
kind: CronJob
metadata:
  name: nightly
spec:
  schedule: "0 3 * * *"
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
          - name: job
            image: busybox:1.35
            command: ["sh", "-c", "echo done"]
EOF
printf 'resources:\\n- deployment.yaml\\n- cronjob.yaml\\n' > /tmp/app/base/kustomization.yaml
printf 'resources:\\n- ../base\\n' > /tmp/app/overlay/kustomization.yaml
cd /tmp/app/base && md5sum deployment.yaml cronjob.yaml kustomization.yaml > /tmp/.md5""")
OUT5 = "kubectl kustomize /tmp/app/overlay | grep -E '^[[:space:]]*(- )?image:' | sed 's/.*image: *//' | sort"
b.nt('사내 미러 레지스트리로 이미지 주소 바꾸기',
     '`/tmp/app/base` 의 Deployment `web`(init 컨테이너 1개, 일반 컨테이너 2개)과 CronJob `nightly` 는 이미지를 Docker Hub 에서 받습니다. 운영 환경에서는 모든 이미지를 사내 미러 **`registry.example.com/mirror/`** 에서 받아야 합니다. 예를 들어 `nginx` 는 `registry.example.com/mirror/nginx` 가 됩니다.\n\n`base` 는 고치지 않고 **`/tmp/app/overlay/kustomization.yaml`** 만 고쳐서, `kubectl kustomize /tmp/app/overlay` 의 결과에서 **모든 이미지**(init 컨테이너와 CronJob 포함)가 미러 주소가 되게 하세요. 태그는 `nginx` 만 `1.27` 로 올리고 나머지는 지금 태그 그대로 둡니다. (실제로 적용하지는 않습니다.)',
     'kustomization 에는 이미지 이름·태그를 바꾸는 전용 항목이 있습니다. 이 항목은 `name` 이 이미지 이름과 **글자 그대로** 같아야 걸립니다. 변환 결과에서 이미지 줄만 뽑아 아직 바뀌지 않은 것이 없는지 확인하세요.',
     "cd /tmp/app/overlay\ncat >> kustomization.yaml <<'EOF'\nimages:\n- name: nginx\n  newName: registry.example.com/mirror/nginx\n  newTag: \"1.27\"\n- name: busybox\n  newName: registry.example.com/mirror/busybox\n- name: docker.io/library/busybox\n  newName: registry.example.com/mirror/busybox\nEOF\nkubectl kustomize . | grep 'image:'\n\n# images 의 name 은 이미지 이름과 글자가 같아야 걸린다. docker.io/library/busybox 는 busybox 와 다른 이름이라 따로 적어야 한다. init 컨테이너·CronJob 의 이미지도 같이 바뀐다",
     S5, [chk('overlay 가 base 를 불러오고 변환된다', 'grep -q "\\.\\./base" /tmp/app/overlay/kustomization.yaml && kubectl kustomize /tmp/app/overlay >/dev/null 2>&1'),
          chk('base 는 고치지 않았다', 'cd /tmp/app/base && [ -s /tmp/.md5 ] && md5sum -c /tmp/.md5 >/dev/null 2>&1'),
          chk('kustomization 이 이미지를 바꾸는 전용 항목을 쓴다', 'grep -Eq "^images:" /tmp/app/overlay/kustomization.yaml'),
          chk('이미지 네 곳이 모두 사내 미러 주소다', '[ "$(' + OUT5 + ' | wc -l | tr -d " ")" = 4 ] && [ "$(' + OUT5 + ' | grep -c "^registry.example.com/mirror/")" = 4 ]'),
          chk('태그가 요구대로다 (nginx 만 올리고 나머지는 그대로)', '[ "$(' + OUT5 + ' | grep -cx "registry.example.com/mirror/nginx:1.27")" = 1 ] && [ "$(' + OUT5 + ' | grep -cx "registry.example.com/mirror/busybox:1.35")" = 3 ]')])

# ---------- 6. overlay 에서 볼륨·마운트·환경 변수 함께 빼기 ----------
S6 = (CLEAN + "\nmkdir -p /tmp/app/base /tmp/app/overlay\n"
      + """cat > /tmp/app/base/deployment.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 1
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sleep", "3600"]
        env:
        - name: LOG_LEVEL
          value: info
        - name: DEBUG_TOKEN
          value: dev-only
        volumeMounts:
        - name: cache
          mountPath: /cache
        - name: debug
          mountPath: /etc/debug
      volumes:
      - name: cache
        emptyDir: {}
      - name: debug
        configMap:
          name: debug-cfg
EOF
cat > /tmp/app/base/configmap.yaml <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
  name: debug-cfg
data:
  trace: "on"
EOF
printf 'resources:\\n- deployment.yaml\\n- configmap.yaml\\n' > /tmp/app/base/kustomization.yaml
printf 'resources:\\n- ../base\\n' > /tmp/app/overlay/kustomization.yaml
cd /tmp/app/base && md5sum deployment.yaml configmap.yaml kustomization.yaml > /tmp/.md5""")
REND6 = 'kubectl kustomize /tmp/app/overlay'
b.nt('운영에서는 디버그용 볼륨과 환경 변수 빼기',
     '`/tmp/app/base` 의 Deployment `web` 에는 개발용 항목이 세 군데 들어 있습니다: 환경 변수 `DEBUG_TOKEN`, 볼륨 `debug`, 그리고 그 볼륨을 `/etc/debug` 로 마운트하는 항목. 운영 overlay(`/tmp/app/overlay`)에서는 이 **세 가지를 모두 뺀** 결과가 나와야 합니다. 나머지(환경 변수 `LOG_LEVEL`, 볼륨 `cache` 와 그 마운트)는 그대로 남아야 합니다.\n\n`base` 는 고치지 말고 **overlay 의 kustomization 만** 고쳐서, 만든 결과를 클러스터에 **적용**해 `web` Pod 가 준비되게 하세요.',
     '패치로 목록의 항목 하나를 지우는 지시어가 있습니다(목록 항목마다 쓰며, 항목은 이름이나 경로로 구분합니다). 볼륨만 지우고 마운트를 남기면 서버가 거부합니다. 먼저 `kubectl kustomize` 결과를 보며 확인하세요.',
     "cd /tmp/app/overlay\ncat > remove-debug.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: web\nspec:\n  template:\n    spec:\n      containers:\n      - name: main\n        env:\n        - name: DEBUG_TOKEN\n          $patch: delete\n        volumeMounts:\n        - name: debug\n          mountPath: /etc/debug\n          $patch: delete\n      volumes:\n      - name: debug\n        $patch: delete\nEOF\nprintf 'patches:\\n- path: remove-debug.yaml\\n' >> kustomization.yaml\nkubectl kustomize .\nkubectl apply -k .\nkubectl rollout status deploy/web --timeout=60s\n\n# 목록은 이름(env·volumes)이나 mountPath(volumeMounts)로 항목을 찾아 합친다. 항목마다 $patch: delete 를 적어야 지워진다. 마운트가 남은 채 볼륨만 지우면 \"volumeMounts[..].name: Not found\" 로 거부된다",
     S6, [chk('overlay 가 base 를 불러오고 변환된다', 'grep -q "\\.\\./base" /tmp/app/overlay/kustomization.yaml && ' + REND6 + ' >/dev/null 2>&1'),
          chk('base 는 고치지 않았다', 'cd /tmp/app/base && [ -s /tmp/.md5 ] && md5sum -c /tmp/.md5 >/dev/null 2>&1'),
          chk('변환 결과에서 개발용 세 항목이 빠지고 나머지는 남았다', 'o=$(' + REND6 + '); ! echo "$o" | grep -q "DEBUG_TOKEN" && ! echo "$o" | grep -q "mountPath: /etc/debug" && ! echo "$o" | grep -q "name: debug$" && echo "$o" | grep -q "name: LOG_LEVEL" && echo "$o" | grep -q "mountPath: /cache" && echo "$o" | grep -q "name: cache"'),
          chk('클러스터의 web 에도 같은 모습으로 적용됐다', 'x=$(' + K + ' get deploy web -o jsonpath=\'{.spec.template.spec.containers[0].env[*].name} {.spec.template.spec.containers[0].volumeMounts[*].mountPath} {.spec.template.spec.volumes[*].name}\'); [ "$x" = "LOG_LEVEL /cache cache" ]'),
          chk('web Pod 가 준비됐다', DEPLOYED('web'))])

# ---------- 7. 1MiB 를 넘는 ConfigMap ----------
S7 = (CLEAN + "\n"
      + "tok=t$(date +%s%N | tail -c 7)\n"
      + "seq 1 60000 | awk -v t=$tok '{printf \"item-%06d=%s-%d\\n\", $1, t, $1*7}' > /tmp/big.txt\n"
      + "md5sum < /tmp/big.txt | cut -c1-32 > /tmp/.big.md5")
MD5IN = K + ' exec deploy/bigapp -- sh -c "md5sum < /data/big.txt" 2>/dev/null | cut -c1-32'
b.nt('1MiB 를 넘는 설정 파일 싣기',
     '`/tmp/big.txt`(약 1.6MB)는 서비스가 시작할 때 `/data/big.txt` 로 읽는 설정 파일입니다. 이 파일로 ConfigMap 을 만들려고 하면 서버가 거부합니다.\n\n거부된 이유를 확인한 뒤, Deployment **`bigapp`**(이미지 `busybox:1.36`, 명령 `sleep 3600`)을 만들어 컨테이너 안 **`/data/big.txt` 가 `/tmp/big.txt` 와 똑같은 내용**이 되게 하세요. 파일은 **ConfigMap 으로** 전달해야 하고, Pod 가 새로 만들어져도 파일이 있어야 합니다(`kubectl exec` 로 직접 넣는 것은 안 됩니다). `/tmp/big.txt` 는 고치지 마세요.',
     '거부 메시지의 한도를 확인하세요. 한도를 넘는 텍스트는 줄이거나 압축해서 담고, 컨테이너가 시작할 때 원래 모양으로 되돌릴 수 있습니다. 압축 파일처럼 글자가 아닌 데이터는 ConfigMap 의 다른 필드에 들어갑니다. 시작할 때 할 일은 init 컨테이너나 명령에서 할 수 있고, 둘이 같은 폴더를 보려면 공유 볼륨이 필요합니다.',
     "kubectl create configmap big --from-file=/tmp/big.txt     # Too long: may not be more than 1048576 bytes\ngzip -k /tmp/big.txt\nkubectl create configmap bigz --from-file=/tmp/big.txt.gz\ncat > /tmp/bigapp.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: bigapp\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: bigapp\n  template:\n    metadata:\n      labels:\n        app: bigapp\n    spec:\n      terminationGracePeriodSeconds: 1\n      volumes:\n      - name: z\n        configMap:\n          name: bigz\n      - name: data\n        emptyDir: {}\n      initContainers:\n      - name: unpack\n        image: busybox:1.36\n        command: [\"sh\", \"-c\", \"gunzip -c /z/big.txt.gz > /data/big.txt\"]\n        volumeMounts:\n        - {name: z, mountPath: /z}\n        - {name: data, mountPath: /data}\n      containers:\n      - name: main\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\n        volumeMounts:\n        - {name: data, mountPath: /data}\nEOF\nkubectl apply -f /tmp/bigapp.yaml\nkubectl rollout status deploy/bigapp --timeout=90s\nkubectl exec deploy/bigapp -- md5sum /data/big.txt; md5sum /tmp/big.txt\n\n# ConfigMap 한 개는 1MiB(1048576 바이트)까지다. 반복이 많은 텍스트는 gzip 으로 크게 줄어든다. gz 는 binaryData 로 들어가고, init 컨테이너가 풀어 emptyDir 에 둔다",
     S7, [chk('원본 파일은 그대로다', '[ -s /tmp/.big.md5 ] && [ "$(md5sum < /tmp/big.txt | cut -c1-32)" = "$(cat /tmp/.big.md5)" ]'),
          chk('bigapp 이 설정 데이터를 ConfigMap 볼륨으로 받는다', 't=0; for n in $(' + K + ' get deploy bigapp -o jsonpath=\'{.spec.template.spec.volumes[*].configMap.name} {.spec.template.spec.volumes[*].projected.sources[*].configMap.name}\'); do s=$(' + K + ' get cm "$n" -o json | wc -c); t=$((t + s)); done; [ "$t" -gt 60000 ]'),
          chk('컨테이너 안 /data/big.txt 가 원본과 같다', DEPLOYED('bigapp') + ' && [ "$(' + MD5IN + ')" = "$(cat /tmp/.big.md5)" ]'),
          chk('Pod 가 새로 떠도 파일이 있다', K + ' rollout restart deploy/bigapp >/dev/null 2>&1 && ' + K + ' rollout status deploy/bigapp --timeout=10s >/dev/null 2>&1 && [ "$(' + MD5IN + ')" = "$(cat /tmp/.big.md5)" ]')])

# ---------- 퀴즈 ----------
b.choice('namePrefix 가 따라가지 못하는 이름', 'base 에 Service `db` 와 Deployment `web` 이 있고, `web` 의 환경 변수 `DB_HOST` 의 값은 글자 그대로 `db` 입니다. prod overlay 에 `namePrefix: prod-` 만 적고 적용하면 어떻게 될까요?',
         '접두사가 어떤 필드까지 알아서 따라가는지 생각해 보세요.',
         ['Service 는 prod-db 가 되지만 환경 변수 값은 db 로 남는다', '환경 변수 값에 적힌 db 도 찾아 prod-db 로 함께 바꿔 준다', '이름이 바뀐 Service 를 가리키는 값이 있다고 적용이 거부된다', 'Deployment 이름에만 prod- 가 붙고 Service 이름은 그대로 db 다'], 0,
         'namePrefix 는 리소스 이름을 바꾸고, Deployment 의 ConfigMap·Secret 참조처럼 kustomize 가 아는 **참조 필드**는 함께 고칩니다. 하지만 환경 변수 `value` 같은 자유 문자열은 그냥 글자라서 건드리지 않습니다. 그래서 `DB_HOST` 가 옛 이름에 머물러 접속이 안 됩니다. 값을 같이 바꾸려면 overlay 에서 패치나 replacements 로 맞춰 줘야 합니다. 적용은 거부되지 않고, Service 이름도 함께 바뀝니다.')
b.fill('images 항목이 이미지를 찾는 이름', 'base 의 Deployment 에 이미지가 `docker.io/library/busybox:1.35` 로 적혀 있습니다. 이 이미지를 사내 미러로 바꾸려는데, kustomization 의 `images` 에서 아래 `name` 이 **글자 그대로** 일치해야 걸립니다. 빈칸에 들어갈 `name` 을 고르세요.',
       '`name` 은 태그를 뺀 이미지 이름입니다. 다른 표기는 다른 이름으로 취급됩니다.',
       'images:\n- name: {0}\n  newName: registry.example.com/mirror/busybox', ['docker.io/library/busybox', 'busybox', 'library/busybox', 'docker.io/library/busybox:1.35', 'docker.io/busybox'], [0],
       '`images` 의 `name` 은 이미지 필드에서 **태그·digest 를 뺀 이름**과 글자 그대로 같을 때만 걸립니다. `docker.io/library/busybox` 와 `busybox` 는 같은 이미지를 가리켜도 다른 이름이라서 따로 적어야 하고, 태그가 붙은 `:1.35` 는 `name` 이 아니라 `newTag` 쪽입니다. `library/busybox`·`docker.io/busybox` 는 파일에 없는 표기입니다.')
b.order('1MiB 를 넘는 설정 파일을 ConfigMap 으로 싣는 순서', '1.6MB 텍스트 설정 파일을 Pod 의 `/data` 에 넣어야 합니다. 처음에는 파일 그대로 ConfigMap 을 만들어 봤고, **그 거부 메시지를 읽은 뒤** 압축해서 싣기로 했습니다. Pod 가 만들어질 때 ConfigMap 은 **이미 있어야** 하고, 확인은 Pod 가 뜬 뒤에 합니다. 순서에 맞게 놓아 보세요.',
         '각 단계가 앞 단계의 결과를 쓰는지 따져 보세요.',
         ['gzip 으로 파일을 압축한다', '압축 파일로 ConfigMap 을 만든다', '파일 그대로 ConfigMap 을 만들어 보고 한도 초과 오류를 읽는다', '컨테이너 안 파일의 내용이 원본과 같은지 확인한다', 'init 컨테이너가 압축을 풀도록 한 Deployment 를 적용한다'], [2, 0, 1, 4, 3],
         '먼저 파일 그대로 만들어 보며 `Too long` 오류와 한도(1048576 바이트)를 확인합니다. 그다음 gzip 으로 줄이고, 그 파일로 ConfigMap 을 만들어야 Pod 가 마운트할 대상이 생깁니다. Deployment 를 적용하면 init 컨테이너가 압축을 풀어 공유 폴더에 두고, 마지막으로 컨테이너 안 파일을 원본과 비교해 확인합니다.')

if __name__ == '__main__':
    preview(b)
