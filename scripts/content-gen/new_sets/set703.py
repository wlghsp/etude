import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 703: k8s 롤아웃·Pod 스펙·Kustomize 응용 5 — 이미 떠 있는 Deployment 에 kustomize 라벨을 붙일 때 selector 불변 오류,
# overlay 에서 리소스·컨테이너·어노테이션 빼기($patch: delete, JSON remove), 폴더 밖 파일을 가져올 때 막히는 kustomize 보안 규칙,
# $(VAR) 치환의 정의 순서, 지킬 수 없는 필수 nodeAffinity 로 Pending 인 Deployment 를 preferred 로 풀기,
# undo 는 ConfigMap 을 되돌리지 않는다, 라벨로 여러 종류 워크로드만 한꺼번에 재시작.
# 단원 63(롤아웃·Pod 스펙·Kustomize·ConfigMap)의 응용 세트. 앞 세트: 482(Kustomize 기본), 494(Pod·볼륨·네트워크), 647(JSON 패치·secretGenerator·해시·diff -k),
#   667(overlay·replacements·component·target 라벨), 683(퍼센트 롤링·Recreate·hostname DNS·dnsPolicy·토큰 마운트·priorityClass). 모두 다른 각도다.
# 겹침 확인: category=k8s 의 terminal 퀘스트 제목 전체(세트 6~697)와 sibling 세트 파일(set641~set697 의 k8s 세트와 696·697 도 읽음)의 과제·퀴즈 제목을 대조했다.
#   1 commonLabels 와 selector 불변: 202 는 labels·includeSelectors 퀴즈뿐이고 terminal 은 없다. 482 는 새 리소스에 labels 붙이기, 667 은 target 으로 대상 고르기.
#      이미 떠 있는 Deployment 에 apply -k 가 selector 불변 오류로 거부되는 걸 읽고 고치는 건 없음.
#   2 overlay 에서 빼기: 482·647·667 은 값을 바꾸거나 더하는 패치뿐. $patch: delete(리소스·컨테이너)와 JSON remove(~1 이스케이프)로 "빼는" 건 없음.
#   3 폴더 밖 파일: 없음. 482(base·overlay 역할 퀴즈)와 667(overlay 겹치기)은 모두 폴더째(../base) 가리킨다. 개별 파일을 ../ 로 가리키다 막히는 규칙은 없음.
#   4 $(VAR) 순서: 198·306 은 $(VAR) 치환 퀴즈, 483 은 command·args 안의 $(VAR). env 안에서 뒤에 정의된 변수를 참조하면 글자 그대로 남는 것과
#      envFrom 변수는 참조된다는 건 없음.
#   5 필수 nodeAffinity: 26 은 required 를 거는 것(terminal), 178·223 은 required·preferred 퀴즈. 지킬 수 없는 required 로 Pending 인 걸 읽고 preferred 로 푸는 건 없음.
#      (퀴즈는 일부러 만들지 않았다.)
#   6 undo 와 ConfigMap: 311·4273 과 645·236·494 는 ConfigMap 을 바꾸고 Pod 에 반영, 230·345 는 undo. undo 가 ConfigMap 을 되돌리지 않아 설정까지 직접 복구해야 하는 건 없음.
#   7 라벨로 고른 여러 종류 재시작: 230·496 은 Deployment 하나의 rollout restart. 라벨 셀렉터로 Deployment·StatefulSet 을 함께 고르는 건 없음.
#   퀴즈: StatefulSet 을 지우면 PVC 가 남는다는 기본 동작은 세트 163(퀴즈 3131) 등에 있어 피했다. 여기는 persistentVolumeClaimRetentionPolicy 의 whenScaled·whenDeleted 를 가르는 문제(없음)., $patch 지시어(없음), 폴더 밖 파일을 고치는 순서(없음). 3·4번 제목은 점검했다.
# 이미지 받기는 기다리지 않는다(busybox 는 미리 받아 있다). 모든 Pod 는 terminationGracePeriodSeconds: 0 으로 빨리 지워지게 한다.

K = 'kubectl -n "$NS"'
CLEAN = ("rm -rf /tmp/lab /tmp/*.txt /tmp/*.yaml /tmp/.s703_*; "
         + K + " delete deployment shop app site report cart search billing notes --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete statefulset ledger cache --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete pod welcome --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete service shop app --ignore-not-found >/dev/null 2>&1; "
         + K + " delete configmap visitor banner debug-flags notes-cfg --ignore-not-found >/dev/null 2>&1\n")
J = lambda kind, n, path: K + f" get {kind} {n} -o jsonpath='{path}'"
# 읽어 온 값이 want 와 같아질 때까지 잠깐(최대 8초) 기다린다. 체크는 15초 안에 끝나야 한다.
WAIT = lambda kind, n, path, want: 'ok=0; for i in 1 2 3 4 5 6 7 8; do [ "$(' + J(kind, n, path) + ')" = "' + want + '" ] && ok=1 && break; sleep 1; done; [ $ok = 1 ]'

b = SetBuilder(703, 'k8s 롤아웃·Pod 스펙·Kustomize 응용 5: 떠 있는 Deployment 의 라벨, overlay 에서 빼기, 폴더 밖 파일, $(VAR) 순서, 필수 어피니티, undo 와 ConfigMap, 라벨로 재시작',
               '이미 떠 있는 Deployment 에 kustomize 로 라벨을 붙일 때 selector 불변 오류 풀기, overlay 에서 리소스·컨테이너·어노테이션 빼기, 폴더 밖 파일을 가져오다 막힌 kustomize 고치기, env 안에서 뒤에 정의된 변수를 참조해 치환이 안 되는 Pod 고치기, 지킬 수 없는 필수 nodeAffinity 로 Pending 인 Deployment 풀기, undo 뒤에도 남는 ConfigMap 값 되돌리기, 라벨로 골라 여러 종류의 워크로드만 한꺼번에 재시작하기를 직접 해 봅니다.',
               'k8s', 'k8s', 63, 90, '🧱',
               [{"title": "Kustomize", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/"}, {"title": "의존하는 환경 변수 정의", "url": "https://kubernetes.io/docs/tasks/inject-data-application/define-interdependent-environment-variables/"}, {"title": "노드 어피니티", "url": "https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#node-affinity"}, {"title": "StatefulSet 업데이트 전략", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#update-strategies"}, {"title": "kubectl rollout restart", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout/kubectl_rollout_restart/"}], 703)

# 1
b.nt('이미 떠 있는 Deployment 에 kustomize 라벨 붙이기',
     '`/tmp/lab/shop` 의 kustomization 은 Deployment `shop` 과 Service `shop` 에 `team` 라벨을 붙이도록 적혀 있습니다. 두 리소스는 이미 클러스터에 떠 있고(라벨 없이), 이 폴더를 `kubectl apply -k` 하면 **오류가 납니다**. 오류를 읽고 원인을 고쳐 적용하세요.\n\n- Deployment·Service·**Pod 템플릿**에 `team` 라벨이 붙어야 합니다 (값은 kustomization 파일에 적힌 그대로)\n- Deployment 를 지우거나 다시 만들지 마세요\n- Service 가 고르는 Pod 의 조건은 그대로여야 합니다\n\n새 Pod 가 준비될 때까지 기다린 뒤 끝내세요.',
     '오류 메시지가 어느 필드가 바뀌어 거부됐다고 말합니다. kustomize 에는 라벨을 붙이는 방법이 둘 있고, 오래된 쪽은 selector 에도 라벨을 넣습니다. 새 쪽은 붙이는 곳을 고를 수 있습니다. `kubectl diff -k` 로 적용 전에 차이를 볼 수 있습니다.',
     "cd /tmp/lab/shop\nkubectl apply -n $NS -k . 2>&1 | tail -3\nT=$(cat /tmp/.s703_team)\ncat > kustomization.yaml <<EOF\nresources:\n- dep.yaml\n- svc.yaml\nlabels:\n- pairs:\n    team: $T\n  includeTemplates: true\nEOF\nkubectl diff -n $NS -k .\nkubectl apply -n $NS -k .\nkubectl rollout status deploy/shop -n $NS --timeout=120s\n\n# 오래된 commonLabels 는 라벨을 Deployment 의 selector 에도 넣어서, 이미 만들어진 Deployment 의 바꿀 수 없는 selector 와 달라져 거부된다.\n# labels 항목은 selector 를 건드리지 않는 것이 기본이고, includeTemplates: true 로 Pod 템플릿에는 붙인다",
     CLEAN + "mkdir -p /tmp/lab/shop && cd /tmp/lab/shop\nset -- blue green gold teal red; shift $(( $(date +%s) % 5 )); T=$1\necho \"$T\" > /tmp/.s703_team\n"
     + "cat > dep.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: shop\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: shop\n  template:\n    metadata:\n      labels:\n        app: shop\n    spec:\n      terminationGracePeriodSeconds: 0\n      containers:\n      - name: web\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\nEOF\n"
     + "cat > svc.yaml <<'EOF'\napiVersion: v1\nkind: Service\nmetadata:\n  name: shop\nspec:\n  selector:\n    app: shop\n  ports:\n  - port: 80\nEOF\n"
     + "printf 'resources:\\n- dep.yaml\\n- svc.yaml\\ncommonLabels:\\n  team: %s\\n' \"$T\" > kustomization.yaml\n"
     + K + " apply -f dep.yaml -f svc.yaml >/dev/null\n" + J('deployment', 'shop', '{.metadata.uid}') + " > /tmp/.s703_uid\n",
     [chk('Deployment 는 처음 만든 그대로다', 'u=$(' + J('deployment', 'shop', '{.metadata.uid}') + '); [ -n "$u" ] && [ "$u" = "$(cat /tmp/.s703_uid)" ]'),
      chk('kustomize 결과가 Deployment 의 selector 를 건드리지 않는다', '[ "$(kubectl kustomize /tmp/lab/shop 2>/dev/null | awk \'/^  selector:/{f=1;next} f&&/^    matchLabels:/{g=1;next} g&&/^      /{print;next} g{exit}\' | tr -d " " | tr "\\n" ",")" = "app:shop," ]'),
      chk('kustomize 결과의 세 곳에 파일에 적힌 라벨이 있다', '[ "$(kubectl kustomize /tmp/lab/shop 2>/dev/null | grep -c "team: $(cat /tmp/.s703_team)")" -ge 3 ]'),
      chk('클러스터의 Deployment·Service·Pod 템플릿에 라벨이 붙었다', 't=$(cat /tmp/.s703_team); [ "$(' + J('deployment', 'shop', '{.metadata.labels.team}') + ')" = "$t" ] && [ "$(' + J('service', 'shop', '{.metadata.labels.team}') + ')" = "$t" ] && [ "$(' + J('deployment', 'shop', '{.spec.template.metadata.labels.team}') + ')" = "$t" ]'),
      chk('Service 가 고르는 Pod 조건은 그대로다', '[ "$(' + J('service', 'shop', '{.spec.selector}') + ')" = \'{"app":"shop"}\' ]'),
      chk('폴더의 kustomization 과 클러스터에 차이가 없다', K + ' diff -k /tmp/lab/shop >/dev/null 2>&1'),
      chk('새 Pod 가 모두 준비됐다', WAIT('deployment', 'shop', '{.status.replicas} {.status.updatedReplicas} {.status.readyReplicas}', '1 1 1'))])
# 2
b.nt('운영 overlay 에서 리소스·컨테이너·어노테이션 빼기',
     '`/tmp/lab/base` 는 개발용으로 그대로 쓰이는 base 이고(고치지 마세요), `/tmp/lab/prod` 의 kustomization 은 지금 base 를 가져오기만 합니다. base 에는 Deployment `app`, Service `app`, ConfigMap `debug-flags` 가 있습니다.\n\n운영(`prod`)에서는 아래가 **빠져야** 합니다. base 파일은 그대로 두고 `prod` 의 kustomization 으로만 해결하세요.\n\n- ConfigMap `debug-flags` 리소스\n- Deployment `app` 의 컨테이너 `debugger` (컨테이너 `main` 은 남김)\n- Deployment `app` 의 어노테이션 `example.com/debug` (다른 어노테이션은 남김)\n\n그리고 `prod` 를 클러스터에 적용하세요.',
     '값을 바꾸는 패치와 달리 "빼는" 패치가 따로 있습니다. 전략적 병합 패치에는 대상을 지우라는 지시어를 쓸 수 있고, JSON 패치에는 필드를 제거하는 동작이 있습니다. JSON 경로에서 키 이름 안의 `/` 는 다른 글자로 바꿔 써야 합니다.',
     "cat > /tmp/lab/prod/kustomization.yaml <<'EOF'\nresources:\n- ../base\npatches:\n- patch: |-\n    apiVersion: v1\n    kind: ConfigMap\n    metadata:\n      name: debug-flags\n    $patch: delete\n- patch: |-\n    apiVersion: apps/v1\n    kind: Deployment\n    metadata:\n      name: app\n    spec:\n      template:\n        spec:\n          containers:\n          - name: debugger\n            $patch: delete\n- target:\n    kind: Deployment\n    name: app\n  patch: |-\n    - op: remove\n      path: /metadata/annotations/example.com~1debug\nEOF\nkubectl kustomize /tmp/lab/prod\nkubectl apply -n $NS -k /tmp/lab/prod\n\n# $patch: delete 는 리소스 전체나 목록 항목(컨테이너)을 지운다. 어노테이션 하나는 JSON 패치 remove 로 지우고, 키의 / 는 ~1 로 쓴다",
     CLEAN + "mkdir -p /tmp/lab/base /tmp/lab/prod\n"
     + "cat > /tmp/lab/base/all.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: app\n  annotations:\n    example.com/debug: \"on\"\n    keep: \"yes\"\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: app\n  template:\n    metadata:\n      labels:\n        app: app\n    spec:\n      terminationGracePeriodSeconds: 0\n      containers:\n      - name: main\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\n      - name: debugger\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\n---\napiVersion: v1\nkind: Service\nmetadata:\n  name: app\nspec:\n  selector:\n    app: app\n  ports:\n  - port: 80\n---\napiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: debug-flags\ndata:\n  LEVEL: verbose\nEOF\n"
     + "printf 'resources:\\n- all.yaml\\n' > /tmp/lab/base/kustomization.yaml\nprintf 'resources:\\n- ../base\\n' > /tmp/lab/prod/kustomization.yaml\ncat /tmp/lab/base/* | md5sum > /tmp/.s703_base\n",
     [chk('base 폴더는 그대로다', '[ "$(cat /tmp/lab/base/* | md5sum)" = "$(cat /tmp/.s703_base)" ]'),
      chk('prod 는 base 를 가져다 쓴다', "grep -v '^[[:space:]]*#' /tmp/lab/prod/kustomization.yaml | grep -q '\\.\\./base'"),
      chk('prod 의 kustomize 결과에서 ConfigMap 이 빠지고 나머지는 남는다', 'R=$(kubectl kustomize /tmp/lab/prod 2>/dev/null); [ -n "$R" ] && ! echo "$R" | grep -q debug-flags && echo "$R" | grep -q "kind: Service" && echo "$R" | grep -q "kind: Deployment"'),
      chk('kustomize 결과에서 컨테이너와 어노테이션이 원하는 대로 빠졌다', 'R=$(kubectl kustomize /tmp/lab/prod 2>/dev/null); echo "$R" | grep -q "name: main" && ! echo "$R" | grep -q "name: debugger" && ! echo "$R" | grep -q "example.com/debug" && echo "$R" | grep -q "keep:"'),
      chk('클러스터에도 반영됐다', '[ "$(' + J('deployment', 'app', '{.spec.template.spec.containers[*].name}') + ')" = main ] && [ -z "$(' + J('deployment', 'app', '{.metadata.annotations.example\\.com/debug}') + ')" ] && ! ' + K + ' get configmap debug-flags >/dev/null 2>&1 && ' + K + ' get service app >/dev/null 2>&1'),
      chk('prod 폴더와 클러스터에 차이가 없다', K + ' diff -k /tmp/lab/prod >/dev/null 2>&1')])
# 3
b.nt('폴더 밖 파일을 가져오다 막힌 kustomize 고치기',
     '`/tmp/lab/site` 의 kustomization 은 같은 폴더의 `dep.yaml`(Deployment `site`)과 옆 폴더 `/tmp/lab/common/banner-cm.yaml`(ConfigMap `banner`)을 합치려 합니다. 그런데 `kubectl kustomize /tmp/lab/site` 가 **오류**를 냅니다. 오류를 읽고 고쳐서 두 리소스가 클러스터에 적용되게 하세요.\n\n- 두 리소스를 각각 `kubectl apply -f` 로 올리는 것으로 때우지 말고, `kubectl kustomize /tmp/lab/site` 가 **추가 옵션 없이** 성공해야 합니다\n- ConfigMap 의 내용은 바꾸지 마세요\n\nPod 가 준비될 때까지 기다린 뒤 끝내세요.',
     '오류 문장 속의 `security` 라는 말이 단서입니다. 기본 설정의 kustomize 는 kustomization 이 있는 폴더 바깥의 개별 파일을 읽지 않습니다. 그런 파일을 쓰는 안전한 방법(폴더째 가져오기, 또는 파일 위치 옮기기)이 있습니다.',
     "kubectl kustomize /tmp/lab/site 2>&1 | head -3\nprintf 'resources:\\n- banner-cm.yaml\\n' > /tmp/lab/common/kustomization.yaml\nprintf 'resources:\\n- dep.yaml\\n- ../common\\n' > /tmp/lab/site/kustomization.yaml\nkubectl kustomize /tmp/lab/site\nkubectl apply -n $NS -k /tmp/lab/site\nkubectl rollout status deploy/site -n $NS --timeout=120s\n\n# 개별 파일(../common/banner-cm.yaml)은 kustomization 폴더 밖이라 거부된다. 폴더를 가져오는 것은 허용되므로 common 에 kustomization.yaml 을 두고 ../common 으로 가리킨다(파일을 site 안으로 옮겨도 된다)",
     CLEAN + "mkdir -p /tmp/lab/site /tmp/lab/common\nT=tok$(date +%s | tail -c 6)\necho \"$T\" > /tmp/.s703_text\n"
     + "cat > /tmp/lab/site/dep.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: site\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: site\n  template:\n    metadata:\n      labels:\n        app: site\n    spec:\n      terminationGracePeriodSeconds: 0\n      containers:\n      - name: web\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\n        envFrom:\n        - configMapRef:\n            name: banner\nEOF\n"
     + "printf 'apiVersion: v1\\nkind: ConfigMap\\nmetadata:\\n  name: banner\\ndata:\\n  TEXT: %s\\n' \"$T\" > /tmp/lab/common/banner-cm.yaml\n"
     + "printf 'resources:\\n- dep.yaml\\n- ../common/banner-cm.yaml\\n' > /tmp/lab/site/kustomization.yaml\n",
     [chk('kustomize 가 추가 옵션 없이 오류 없이 끝난다', 'kubectl kustomize /tmp/lab/site >/dev/null 2>&1'),
      chk('결과에 Deployment 와 ConfigMap 이 모두 있다', 'R=$(kubectl kustomize /tmp/lab/site 2>/dev/null); echo "$R" | grep -q "kind: Deployment" && echo "$R" | grep -q "kind: ConfigMap" && echo "$R" | grep -q "name: banner"'),
      chk('ConfigMap 의 내용이 처음 그대로 클러스터에 있다', '[ "$(' + J('configmap', 'banner', '{.data.TEXT}') + ')" = "$(cat /tmp/.s703_text)" ]'),
      chk('폴더와 클러스터에 차이가 없다', K + ' diff -k /tmp/lab/site >/dev/null 2>&1'),
      chk('Pod 가 준비됐다', WAIT('deployment', 'site', '{.status.readyReplicas}', '1'))])
# 4
b.nt('치환이 안 된 $(VAR) 값 고치기',
     'Pod `welcome` 은 `/tmp/lab/welcome.yaml` 로 만들었고, 환경 변수 `NAME` 은 ConfigMap `visitor` 에서 들어옵니다. 그런데 Pod 안에서 환경 변수 `GREETING` 과 `FOOTER` 를 읽어 보면 `$(...)` 가 **글자 그대로** 남아 있거나 일부만 풀려 있습니다.\n\n`GREETING` 은 `이름, welcome to the 장소` 꼴로, `FOOTER` 는 `GREETING` 을 대괄호로 감싸고 뒤에 ` see you` 를 붙인 꼴로 **풀려서** 나와야 합니다.\n\n- 값 안의 `$(...)` 참조는 그대로 두세요 (결과 문장을 직접 적어 넣으면 안 됩니다)\n- `NAME` 은 계속 ConfigMap 에서 와야 합니다\n\n고친 Pod 가 Running 이 될 때까지 기다린 뒤 끝내세요.',
     '`$(이름)` 참조는 **그 변수보다 앞에 정의된** 변수만 풀립니다. 목록의 순서와 변수들이 서로 어디에서 오는지를 보세요. 이미 만들어진 Pod 의 환경 변수는 바꿀 수 없습니다.',
     "kubectl exec welcome -n $NS -- printenv GREETING FOOTER\ncat > /tmp/lab/welcome.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: welcome\nspec:\n  terminationGracePeriodSeconds: 0\n  containers:\n  - name: main\n    image: busybox:1.36\n    command: [\"sleep\", \"3600\"]\n    envFrom:\n    - configMapRef:\n        name: visitor\n    env:\n    - name: PLACE\n      value: \"@P@\"\n    - name: GREETING\n      value: \"$(NAME), welcome to the $(PLACE)\"\n    - name: FOOTER\n      value: \"[$(GREETING)] see you\"\nEOF\nsed -i \"s/@P@/$(cat /tmp/.s703_p)/\" /tmp/lab/welcome.yaml\nkubectl delete pod welcome -n $NS --grace-period=1\nkubectl apply -n $NS -f /tmp/lab/welcome.yaml\nkubectl wait --for=condition=Ready pod/welcome -n $NS --timeout=120s\nkubectl exec welcome -n $NS -- printenv GREETING FOOTER\n\n# $(VAR) 는 목록에서 앞에 정의된 변수(그리고 envFrom 으로 들어온 변수)만 참조할 수 있다. 뒤에 정의된 변수를 참조하면 치환되지 않고 글자 그대로 남는다. NAME 은 envFrom 이라 이미 풀리고, PLACE → GREETING → FOOTER 순으로 정의해야 한다",
     CLEAN + "mkdir -p /tmp/lab\nset -- Mina Jun Arin Sol Dara; shift $(( $(date +%s) % 5 )); N=$1\nset -- harbor meadow station library garden; shift $(( $(date +%s) / 7 % 5 )); P=$1\necho \"$N\" > /tmp/.s703_n; echo \"$P\" > /tmp/.s703_p\n"
     + K + ' create configmap visitor --from-literal=NAME="$N" >/dev/null\n'
     + "sed \"s/@P@/$P/\" > /tmp/lab/welcome.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: welcome\nspec:\n  terminationGracePeriodSeconds: 0\n  containers:\n  - name: main\n    image: busybox:1.36\n    command: [\"sleep\", \"3600\"]\n    envFrom:\n    - configMapRef:\n        name: visitor\n    env:\n    - name: FOOTER\n      value: \"[$(GREETING)] see you\"\n    - name: GREETING\n      value: \"$(NAME), welcome to the $(PLACE)\"\n    - name: PLACE\n      value: \"@P@\"\nEOF\n"
     + K + " apply -f /tmp/lab/welcome.yaml >/dev/null\n",
     [chk('Pod 가 Running 이다', '[ "$(' + J('pod', 'welcome', '{.status.phase}') + ')" = Running ]'),
      chk('GREETING 이 풀린 문장으로 나온다', 'n=$(cat /tmp/.s703_n); p=$(cat /tmp/.s703_p); [ "$(' + K + ' exec welcome -- printenv GREETING)" = "$n, welcome to the $p" ]'),
      chk('FOOTER 가 풀린 문장으로 나온다', 'n=$(cat /tmp/.s703_n); p=$(cat /tmp/.s703_p); [ "$(' + K + ' exec welcome -- printenv FOOTER)" = "[$n, welcome to the $p] see you" ]'),
      chk('값에 결과를 직접 적지 않고 참조를 썼다', 'g=$(' + J('pod', 'welcome', '{.spec.containers[0].env[?(@.name=="GREETING")].value}') + '); f=$(' + J('pod', 'welcome', '{.spec.containers[0].env[?(@.name=="FOOTER")].value}') + '); echo "$g" | grep -q \'[$](NAME)\' && echo "$g" | grep -q \'[$](PLACE)\' && echo "$f" | grep -q \'[$](GREETING)\''),
      chk('NAME 은 여전히 ConfigMap 에서 온다', '[ -z "$(' + J('pod', 'welcome', '{.spec.containers[0].env[?(@.name=="NAME")].value}') + ')" ] && [ "$(' + J('configmap', 'visitor', '{.data.NAME}') + ')" = "$(cat /tmp/.s703_n)" ] && [ "$(' + K + ' exec welcome -- printenv NAME)" = "$(cat /tmp/.s703_n)" ]')])
# 5
b.nt('지킬 수 없는 배치 조건으로 Pending 인 Deployment',
     'Deployment `report`(복제본 1)의 Pod 가 계속 **Pending** 입니다. 이 앱은 `disktype=ssd` 노드를 좋아하지만, 없으면 **아무 노드에서나 떠도 됩니다**.\n\n1. Pod 의 `PodScheduled` 조건에 적힌 **reason** 한 단어를 `/tmp/reason.txt` 에 저장 (Pod 가 Pending 일 때 읽으세요)\n2. Pod 가 뜨도록 고치되, **ssd 노드를 선호하는 뜻은 남기세요** (선호 조건을 지우면 안 됩니다)\n\nDeployment 를 지우고 다시 만들지는 마세요. 새 Pod 가 준비될 때까지 기다린 뒤 끝내세요.',
     'Pod 조건의 reason 은 `status.conditions` 에 있습니다. 노드 어피니티에는 반드시 지켜야 하는 조건과, 맞으면 좋지만 못 지켜도 되는 조건 두 종류가 있고, 필드 이름이 길게 서로 다릅니다. `describe` 의 이벤트에서 스케줄러의 메시지를 읽어 보세요.',
     "kubectl get pods -n $NS -l app=report\nkubectl get pods -n $NS -l app=report -o jsonpath='{.items[0].status.conditions[?(@.type==\"PodScheduled\")].reason}' > /tmp/reason.txt\ncat /tmp/reason.txt\nkubectl patch deployment report -n $NS --type json -p '[{\"op\":\"remove\",\"path\":\"/spec/template/spec/affinity/nodeAffinity/requiredDuringSchedulingIgnoredDuringExecution\"},{\"op\":\"add\",\"path\":\"/spec/template/spec/affinity/nodeAffinity/preferredDuringSchedulingIgnoredDuringExecution\",\"value\":[{\"weight\":50,\"preference\":{\"matchExpressions\":[{\"key\":\"disktype\",\"operator\":\"In\",\"values\":[\"ssd\"]}]}}]}]'\nkubectl rollout status deploy/report -n $NS --timeout=120s\n\n# Pod 조건의 reason 은 Unschedulable. requiredDuring... 는 맞는 노드가 없으면 Pod 를 못 띄우고, preferredDuring... 은 맞으면 선호할 뿐 없어도 아무 노드에 뜬다",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: report\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: report\n  template:\n    metadata:\n      labels:\n        app: report\n    spec:\n      terminationGracePeriodSeconds: 0\n      affinity:\n        nodeAffinity:\n          requiredDuringSchedulingIgnoredDuringExecution:\n            nodeSelectorTerms:\n            - matchExpressions:\n              - key: disktype\n                operator: In\n                values:\n                - ssd\n      containers:\n      - name: main\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\nEOF\n"
     + "for i in $(seq 1 20); do [ -n \"$(" + K + " get pods -l app=report -o jsonpath='{.items[0].status.conditions[?(@.type==\"PodScheduled\")].reason}' 2>/dev/null)\" ] && break; sleep 1; done\n"
     + J('deployment', 'report', '{.metadata.uid}') + " > /tmp/.s703_uid\n",
     [chk('Pod 조건의 reason 을 저장했다', '[ -s /tmp/reason.txt ] && [ "$(tr -d "[:space:]" < /tmp/reason.txt)" = Unschedulable ]'),
      chk('처음의 Deployment 이고 복제본은 그대로다', 'u=$(' + J('deployment', 'report', '{.metadata.uid}') + '); [ -n "$u" ] && [ "$u" = "$(cat /tmp/.s703_uid)" ] && [ "$(' + J('deployment', 'report', '{.spec.replicas}') + ')" = 1 ]'),
      chk('반드시 지켜야 하는 배치 조건은 더 없다', 'p="{.spec.template.spec"; [ -z "$(' + K + ' get deployment report -o jsonpath="$p.affinity.nodeAffinity.requiredDuringSchedulingIgnoredDuringExecution}")" ] && [ -z "$(' + K + ' get deployment report -o jsonpath="$p.nodeSelector}")" ]'),
      chk('ssd 노드를 선호하는 뜻은 남아 있다', 'p="{.spec.template.spec.affinity.nodeAffinity.preferredDuringSchedulingIgnoredDuringExecution[*].preference.matchExpressions[*]"; ' + K + ' get deployment report -o jsonpath="$p.key}" | grep -qw disktype && ' + K + ' get deployment report -o jsonpath="$p.values[*]}" | grep -qw ssd'),
      chk('새 Pod 가 떠서 준비됐고 옛 Pod 는 정리됐다', WAIT('deployment', 'report', '{.status.replicas} {.status.updatedReplicas} {.status.readyReplicas}', '1 1 1'))])
# 6
b.nt('되돌렸는데 설정은 그대로일 때',
     'Deployment `notes` 는 ConfigMap `notes-cfg` 를 환경 변수로 받습니다. 방금 배포에서 Pod 템플릿(환경 변수 `VERSION`)과 ConfigMap 의 값이 **둘 다** 바뀌었고, 앱이 이상해졌습니다. 직전 정상 상태의 ConfigMap 은 `/tmp/lab/notes-cfg.good.yaml` 에 있습니다.\n\n`VERSION` 과 ConfigMap 의 `MSG` 가 **둘 다 직전 정상 값**으로 돌아가고, **실행 중인 Pod 안에서도** 그 값이 보이게 하세요. Deployment 를 지우고 다시 만들지는 마세요. 새 Pod 가 준비될 때까지 기다린 뒤 끝내세요.',
     '롤아웃 되돌리기는 Pod 템플릿만 이전 리비전으로 돌립니다. ConfigMap 의 내용이 어떻게 되는지, 그리고 환경 변수로 받은 값은 Pod 가 언제 읽는지 생각해 보세요.',
     "kubectl rollout history deploy/notes -n $NS\nkubectl apply -n $NS -f /tmp/lab/notes-cfg.good.yaml\nkubectl rollout undo deploy/notes -n $NS\nkubectl rollout status deploy/notes -n $NS --timeout=120s\nkubectl exec deploy/notes -n $NS -- printenv VERSION MSG\n\n# undo 는 Pod 템플릿만 되돌리고 ConfigMap 은 건드리지 않는다. 환경 변수는 Pod 가 시작할 때 읽으므로, ConfigMap 을 먼저 고친 뒤 undo 로 새 Pod 가 뜨게 하면 둘 다 정상 값이 된다(undo 를 먼저 했다면 rollout restart 가 필요하다)",
     CLEAN + "mkdir -p /tmp/lab\nT=ok$(date +%s | tail -c 6); echo \"$T\" > /tmp/.s703_good\n"
     + "printf 'apiVersion: v1\\nkind: ConfigMap\\nmetadata:\\n  name: notes-cfg\\ndata:\\n  MSG: %s\\n' \"$T\" > /tmp/lab/notes-cfg.good.yaml\n"
     + K + " delete configmap notes-cfg --ignore-not-found >/dev/null 2>&1\n"
     + K + " apply -f /tmp/lab/notes-cfg.good.yaml >/dev/null\n"
     + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: notes\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: notes\n  template:\n    metadata:\n      labels:\n        app: notes\n    spec:\n      terminationGracePeriodSeconds: 0\n      containers:\n      - name: c\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\n        envFrom:\n        - configMapRef:\n            name: notes-cfg\n        env:\n        - name: VERSION\n          value: \"1\"\nEOF\n"
     + K + " rollout status deployment/notes --timeout=60s >/dev/null 2>&1\n"
     + K + " patch configmap notes-cfg --type merge -p '{\"data\":{\"MSG\":\"broken\"}}' >/dev/null\n"
     + K + " set env deployment/notes VERSION=2 >/dev/null\n"
     + K + " rollout status deployment/notes --timeout=60s >/dev/null 2>&1\n"
     + J('deployment', 'notes', '{.metadata.uid}') + " > /tmp/.s703_uid\n",
     [chk('처음의 Deployment 이다', 'u=$(' + J('deployment', 'notes', '{.metadata.uid}') + '); [ -n "$u" ] && [ "$u" = "$(cat /tmp/.s703_uid)" ]'),
      chk('Pod 템플릿의 VERSION 이 직전 정상 값이다', '[ "$(' + J('deployment', 'notes', '{.spec.template.spec.containers[0].env[?(@.name=="VERSION")].value}') + ')" = 1 ]'),
      chk('ConfigMap 의 MSG 가 직전 정상 값이다', '[ "$(' + J('configmap', 'notes-cfg', '{.data.MSG}') + ')" = "$(cat /tmp/.s703_good)" ]'),
      chk('새 Pod 가 모두 준비됐다', WAIT('deployment', 'notes', '{.status.replicas} {.status.updatedReplicas} {.status.readyReplicas}', '1 1 1')),
      chk('실행 중인 Pod 안에서 두 값이 정상으로 보인다', '[ "$(' + K + ' exec deploy/notes -- printenv VERSION)" = 1 ] && [ "$(' + K + ' exec deploy/notes -- printenv MSG)" = "$(cat /tmp/.s703_good)" ]')])
# 7
b.nt('라벨로 골라 여러 종류의 워크로드만 재시작하기',
     '네임스페이스에 워크로드 넷이 있습니다. Deployment 와 StatefulSet 이 섞여 있고, 워크로드 오브젝트의 `tier` 라벨이 `front` 인 것과 `back` 인 것이 있습니다.\n\n`tier` 가 `front` 인 워크로드(종류와 개수는 직접 확인하세요)만 **한 번씩 재시작**하세요. `back` 인 것은 건드리면 안 됩니다. 라벨로 고르는 방법을 쓰고, 이름을 하나씩 나열하는 방식은 피하세요. 새 Pod 가 모두 준비될 때까지 기다린 뒤 끝내세요.',
     '재시작 명령의 `--help` 에서 대상을 고르는 방법을 보세요. 라벨은 Pod 가 아니라 워크로드 오브젝트에 붙은 것을 봅니다(`--show-labels`).',
     "kubectl get deployment,statefulset -n $NS --show-labels\nkubectl rollout restart deployment,statefulset -n $NS -l tier=front\nkubectl rollout status deployment -n $NS -l tier=front --timeout=120s\nkubectl rollout status statefulset -n $NS -l tier=front --timeout=120s\n\n# 종류를 쉼표로 이어 쓰고 -l 로 고르면 한 번에 front 인 것만 재시작된다. --all 이나 이름 나열은 back 까지 건드리거나 빠뜨리기 쉽다",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: cart\n  labels:\n    tier: front\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: cart\n  template:\n    metadata:\n      labels:\n        app: cart\n    spec:\n      terminationGracePeriodSeconds: 0\n      containers:\n      - name: c\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\n---\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: search\n  labels:\n    tier: front\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: search\n  template:\n    metadata:\n      labels:\n        app: search\n    spec:\n      terminationGracePeriodSeconds: 0\n      containers:\n      - name: c\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\n---\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: billing\n  labels:\n    tier: back\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: billing\n  template:\n    metadata:\n      labels:\n        app: billing\n    spec:\n      terminationGracePeriodSeconds: 0\n      containers:\n      - name: c\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\n---\napiVersion: apps/v1\nkind: StatefulSet\nmetadata:\n  name: cache\n  labels:\n    tier: front\nspec:\n  serviceName: cache\n  replicas: 1\n  podManagementPolicy: Parallel\n  selector:\n    matchLabels:\n      app: cache\n  template:\n    metadata:\n      labels:\n        app: cache\n    spec:\n      terminationGracePeriodSeconds: 0\n      containers:\n      - name: c\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\nEOF\n"
     + K + " rollout status deploy/cart deploy/search deploy/billing sts/cache --timeout=60s >/dev/null 2>&1\n",
     [chk('front 인 Deployment 둘이 재시작됐다', 'for d in cart search; do [ -n "$(' + J('deployment', '$d', '{.spec.template.metadata.annotations.kubectl\\.kubernetes\\.io/restartedAt}') + ')" ] || exit 1; done'),
      chk('front 인 StatefulSet 도 재시작됐다', '[ -n "$(' + J('statefulset', 'cache', '{.spec.template.metadata.annotations.kubectl\\.kubernetes\\.io/restartedAt}') + ')" ]'),
      chk('back 인 워크로드는 건드리지 않았다', '[ -z "$(' + J('deployment', 'billing', '{.spec.template.metadata.annotations.kubectl\\.kubernetes\\.io/restartedAt}') + ')" ] && [ "$(' + J('deployment', 'billing', '{.metadata.annotations.deployment\\.kubernetes\\.io/revision}') + ')" = 1 ]'),
      chk('각 Deployment 는 한 번만 재시작됐다', 'for d in cart search; do [ "$(' + J('deployment', '$d', '{.metadata.annotations.deployment\\.kubernetes\\.io/revision}') + ')" = 2 ] || exit 1; done'),
      chk('새 Pod 가 모두 준비됐다', 'ok=0; for i in 1 2 3 4 5 6 7 8; do a=$(' + K + ' get deployment cart search -o jsonpath="{range .items[*]}{.status.replicas}{.status.updatedReplicas}{.status.readyReplicas} {end}"); r=$(' + J('statefulset', 'cache', '{.status.currentRevision}') + '); u=$(' + J('statefulset', 'cache', '{.status.updateRevision}') + '); [ "$a" = "111 111 " ] && [ "$(' + J('statefulset', 'cache', '{.status.updatedReplicas} {.status.readyReplicas}') + ')" = "1 1" ] && [ "$r" = "$u" ] && ok=1 && break; sleep 1; done; [ $ok = 1 ]')])
# 8
b.choice('PVC 보존 정책이 정한 삭제 범위', '복제본이 3인 StatefulSet 에 `persistentVolumeClaimRetentionPolicy` 로 `whenScaled: Delete`, `whenDeleted: Retain` 이 걸려 있습니다. 복제본을 **1 로 줄인** 다음, StatefulSet 자체를 **지웠습니다.** Pod 마다 받은 PVC 는 어떻게 될까요?', '정책의 두 항목이 각각 어떤 사건(개수를 줄일 때, 오브젝트를 지울 때)에 적용되는지 나눠서 보세요.',
         ['줄일 때 1·2번 PVC 가 지워지고, StatefulSet 을 지운 뒤에도 0번 PVC 는 남는다', '줄여도 PVC 는 모두 남고, StatefulSet 을 지울 때 모두 함께 지워진다', '줄일 때 1·2번 PVC 가 지워지고, StatefulSet 을 지울 때 0번도 함께 지워진다', '줄일 때도 지울 때도 PVC 는 하나도 지워지지 않고 모두 남는다'], 0,
         '`whenScaled` 는 복제본을 줄여 없어지는 번호의 PVC 에, `whenDeleted` 는 StatefulSet 을 지울 때 모든 PVC 에 적용됩니다. 그래서 `whenScaled: Delete` 면 1·2번 PVC 가 줄일 때 지워지고, `whenDeleted: Retain` 이라 StatefulSet 을 지워도 남아 있던 0번 PVC 는 그대로입니다(k3s v1.35 에서 확인). 두 항목의 기본값은 모두 Retain 이라 정책을 쓰지 않으면 PVC 는 줄여도 지워도 남습니다.')
# 9
b.fill('overlay 에서 컨테이너 하나를 지우는 지시어', 'strategic merge 패치에서 `containers` 목록의 `debugger` 항목을 **지우도록** 하는 줄을 완성하세요.', '리소스 전체를 뺄 때도 같은 지시어를 씁니다.',
       'containers:\n- name: debugger\n  $patch: {0}', ['delete', 'remove', 'drop', 'omit', 'unset'], [0],
       '`$patch: delete` 는 strategic merge 패치에서 목록 항목(여기서는 이름이 `debugger` 인 컨테이너)이나 리소스 전체를 지우는 지시어입니다. 같은 자리에 `replace`(항목째 바꾸기)와 `merge` 도 쓸 수 있습니다. JSON 패치에서는 동작 이름이 `remove` 이지만, `$patch` 지시어의 값으로는 `remove`·`drop`·`omit`·`unset` 이 없습니다.')
# 10
b.order('폴더 밖 파일 때문에 막힌 kustomize 를 고쳐 적용하는 순서', '`resources` 에 `../common/banner-cm.yaml` 같은 **폴더 밖의 개별 파일**을 적었다가 막힌 kustomize 를 고쳐 클러스터에 적용합니다. 막힌 이유를 확인하는 것부터 적용까지 일어나야 하는 순서로 놓으세요. 폴더를 가리키려면 가리킬 폴더에 kustomization 이 먼저 있어야 하고, 적용은 합쳐진 결과를 확인한 뒤에 합니다.', '각 단계가 앞 단계의 결과를 필요로 하는지 생각해 보세요.',
         ['앱의 kustomization.yaml 에서 파일 대신 그 폴더를 가리키도록 고친다', 'kubectl apply -k 로 클러스터에 적용한다', '오류 메시지를 읽고 그 파일이 kustomization 폴더 밖이라 거부됐다는 것을 확인한다', 'kubectl kustomize 로 합쳐진 결과가 정상으로 나오는지 본다', '공유 폴더에 그 파일을 resources 로 담은 kustomization.yaml 을 만든다'], [2, 4, 0, 3, 1],
         '먼저 오류를 읽어 폴더 밖 파일이라는 원인을 확인합니다. kustomize 는 폴더를 resources 로 가져올 수 있으므로, 공유 폴더에 kustomization.yaml 을 만들어 둔 뒤에야 앱의 kustomization 이 그 폴더를 가리킬 수 있습니다. 그다음 `kubectl kustomize` 로 결과를 확인하고 마지막에 `apply -k` 로 반영합니다. 기본 보안 규칙을 끄는 옵션도 있지만 다른 사람이 같은 폴더를 쓸 때 막히므로 구조로 푸는 편이 낫습니다.')

if __name__ == '__main__':
    preview(b)
