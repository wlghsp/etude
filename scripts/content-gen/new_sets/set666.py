import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 666: 워크로드와 설정 실전 — 문제 Pod 를 Deployment 에서 빼내기, ReplicaSet 의 Pod 입양, Secret 타입의 필수 키,
#   새 리비전이 생기는 변경과 안 생기는 변경, 멈춘 채 만든 Job 시작하기, apply 가 지우는 것과 남기는 것, 파일 이름과 다른 ConfigMap 키.
# 앞 세트와 겹침 점검(전체 k8s terminal 퀘스트 + 형제 파일 645/646/647/653/654):
#  - 빼내기: 483(ReplicaSet 을 직접 늘려도 되돌아간다·ownerReferences)·227(라벨로 Service 연결)과 달리, 라벨을 바꿔 Deployment 에서 Pod 를 떼고 대신 새 Pod 가 뜨는 것을 다룬다(새 주제).
#  - 입양: 483/487 은 주인을 거슬러 올라가 읽기만 한다. 먼저 있던 Pod 를 새 ReplicaSet 이 입양하는 것은 없다.
#  - Secret 타입: 12/236/645 는 Opaque 와 stringData·docker-registry(487) 까지. 타입별 필수 키 검증은 없다.
#  - 리비전: 230/345/496/500 은 이력 읽기·사유·옛 버전. 어떤 변경이 리비전을 만드는지(템플릿만)는 없다.
#  - 멈춘 Job: 233/493/653 은 실행·한도·병렬 수. Job suspend 는 없다(497 은 CronJob suspend).
#  - apply: 342/484/492/647/653 은 diff·server-side·prune. 파일에서 지운 항목만 지우고 kubectl 로 넣은 것은 남기는 3-way 병합은 없다.
#  - ConfigMap 키 이름: 236/487 은 --from-file 기본형과 items. 키 이름을 파일 이름과 다르게 정하는 것은 없다.
# 샌드박스: 세션 쿼터(pods 12, limits.cpu 4)를 위해 Pod 는 2~3개 이하, 작업마다 정리한다. 이미지는 nginx·busybox.

K = 'kubectl -n "$NS"'
CLEAN = ('rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/conf /tmp/uids /tmp/got; '
         + K + ' delete deployment web --ignore-not-found --cascade=foreground --wait=true --timeout=90s >/dev/null 2>&1; '
         + K + ' delete replicaset --all --ignore-not-found --cascade=foreground --wait=true --timeout=60s >/dev/null 2>&1; '
         + K + ' delete replicaset adopt --ignore-not-found --cascade=foreground --wait=true --timeout=60s >/dev/null 2>&1; '
         + K + ' delete pod -l app=web-debug --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; '
         + K + ' delete pod adopt-a adopt-b --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; '
         + K + ' delete job report --ignore-not-found --cascade=foreground --wait=true --timeout=60s >/dev/null 2>&1; '
         + K + ' delete secret login --ignore-not-found >/dev/null 2>&1; '
         + K + ' delete configmap proxy --ignore-not-found >/dev/null 2>&1')

b = SetBuilder(666, '워크로드와 설정 실전: Pod 빼내기, ReplicaSet 의 입양, Secret 타입, 리비전이 생기는 변경, 멈춘 Job, apply 의 병합, ConfigMap 키 이름',
               'Deployment 에서 문제 Pod 하나만 라벨을 바꿔 빼내 조사하기, 이미 떠 있는 Pod 를 새 ReplicaSet 이 입양하는 모습, Secret 타입이 요구하는 필수 키, 롤아웃 이력이 늘어나는 변경과 늘지 않는 변경 구별하기, 멈춘 채 만든 Job 을 시작하기, 파일에서 지운 항목만 지우고 손으로 넣은 값은 남기는 apply 의 병합, 파일 이름과 다른 ConfigMap 키 만들기를 직접 해 봅니다. 모든 작업은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 7, 231, '🧰',
               [{"title": "ReplicaSet", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/"},
                {"title": "Secret 타입", "url": "https://kubernetes.io/docs/concepts/configuration/secret/#secret-types"},
                {"title": "Job 일시 중지", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/#suspending-a-job"},
                {"title": "선언형 관리(apply)", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/"}], 3)

# 1
b.nt('문제 Pod 하나만 Deployment 에서 빼내기',
     'Deployment `web` 의 Pod 2개 중 하나가 이상하게 동작합니다. 지우면 원인을 잃으니, **그 Pod 는 살려 둔 채 Deployment 에서만 떼어 내** 조사하려고 합니다. Pod 아무거나 하나를 골라 `app` 라벨을 바꾸는 방식으로 Deployment 가 더는 자기 Pod 로 보지 않게 하고, 그 Pod 이름을 `/tmp/isolated.txt` 에 저장하세요. Deployment 는 Pod 2개를 다시 채워야 합니다.\n\n(Pod 가 뜰 때까지 `kubectl rollout status deployment/web` 으로 기다린 뒤 시작하세요.)',
     'Deployment 와 ReplicaSet 은 Pod 를 라벨로 찾습니다. 라벨이 달라지면 어떻게 될까요?',
     'p=$(kubectl get pods -n "$NS" -l app=web -o name | head -1 | cut -d/ -f2)\nkubectl label pod "$p" -n "$NS" app=web-debug --overwrite\necho "$p" > /tmp/isolated.txt\nkubectl get pods -n "$NS" --show-labels\n\n# 라벨이 selector 와 안 맞으면 ReplicaSet 이 Pod 를 놓아 주고(ownerReferences 가 사라진다) 부족한 만큼 새 Pod 를 띄운다. 놓아 준 Pod 는 그대로 살아 있어 로그·exec 로 조사할 수 있다',
     CLEAN + '\n' + K + ' create deployment web --image=nginx --replicas=2 >/dev/null; i=0; while [ "$(' + K + ' get pods -l app=web -o name | wc -l)" -lt 2 ] && [ $i -lt 10 ]; do sleep 1; i=$((i+1)); done',
     [chk('저장한 이름의 Pod 가 아직 살아 있다', '[ -s /tmp/isolated.txt ] && p=$(tr -d " \\r\\n" < /tmp/isolated.txt) && [ -n "$(' + K + ' get pod "$p" -o jsonpath=\'{.metadata.labels.pod-template-hash}\')" ] && [ -z "$(' + K + ' get pod "$p" -o jsonpath=\'{.metadata.deletionTimestamp}\')" ]'),
      chk('그 Pod 는 더 이상 Deployment 의 Pod 가 아니다', 'p=$(tr -d " \\r\\n" < /tmp/isolated.txt) && [ -n "$p" ] && [ -z "$(' + K + ' get pod "$p" -o jsonpath=\'{.metadata.ownerReferences[*].name}\')" ] && [ "$(' + K + ' get pod "$p" -o jsonpath=\'{.metadata.labels.app}\')" != web ]'),
      chk('Deployment 의 Pod 는 다시 2개다', 'i=0; while [ "$(' + K + ' get pods -l app=web -o jsonpath=\'{range .items[*]}{.metadata.name}|{.metadata.deletionTimestamp}{"\\n"}{end}\' | grep -c "|$")" != 2 ] && [ $i -lt 6 ]; do sleep 1; i=$((i+1)); done; [ "$(' + K + ' get pods -l app=web -o jsonpath=\'{range .items[*]}{.metadata.name}|{.metadata.deletionTimestamp}{"\\n"}{end}\' | grep -c "|$")" = 2 ]')])
# 2
b.nt('먼저 떠 있던 Pod 를 ReplicaSet 이 입양하기',
     'Pod `adopt-a`, `adopt-b` 가 라벨 `app=adopt` 로 이미 떠 있습니다. 이 둘을 **지우거나 다시 만들지 않고** 주인(ReplicaSet)을 붙여 주세요. `/tmp/rs.yaml` 에 복제본 2개짜리 ReplicaSet 을 써서 적용하면 됩니다(이름은 마음대로, 컨테이너는 nginx).\n\n적용한 뒤에도 Pod 는 그 둘뿐이어야 하고, 두 Pod 의 주인이 그 ReplicaSet 으로 나와야 합니다.',
     'ReplicaSet 은 selector 에 맞는 Pod 중 주인이 없는 것을 자기 Pod 로 센 다음, 모자란 만큼만 만듭니다. 라벨을 어떻게 맞춰야 할까요?',
     'cat > /tmp/rs.yaml <<\'EOF\'\napiVersion: apps/v1\nkind: ReplicaSet\nmetadata:\n  name: adopt\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: adopt\n  template:\n    metadata:\n      labels:\n        app: adopt\n    spec:\n      containers:\n      - name: nginx\n        image: nginx\nEOF\nkubectl apply -n "$NS" -f /tmp/rs.yaml\nkubectl get pods -n "$NS" -l app=adopt\nkubectl get pod adopt-a -n "$NS" -o jsonpath=\'{.metadata.ownerReferences[0].kind}/{.metadata.ownerReferences[0].name}\'\n\n# selector 에 맞고 주인이 없는 Pod 는 ReplicaSet 이 입양한다. 이미 2개가 있으니 새로 만들지 않는다. selector 를 다르게 쓰면 입양 없이 새 Pod 2개가 생겨 Pod 가 4개가 된다',
     CLEAN + '\n' + K + ' run adopt-a --image=nginx --labels=app=adopt >/dev/null; ' + K + ' run adopt-b --image=nginx --labels=app=adopt >/dev/null; '
     + K + ' get pod adopt-a adopt-b -o jsonpath=\'{range .items[*]}{.metadata.uid} {end}\' > /tmp/uids',
     [chk('ReplicaSet 파일이 있다', '[ -s /tmp/rs.yaml ]'),
      chk('두 Pod 가 같은 ReplicaSet 의 Pod 가 됐다', 'o=$(' + K + ' get pod adopt-a -o jsonpath=\'{.metadata.ownerReferences[0].kind}/{.metadata.ownerReferences[0].name}\'); case "$o" in ReplicaSet/?*) ;; *) exit 1;; esac; [ "$(' + K + ' get pod adopt-b -o jsonpath=\'{.metadata.ownerReferences[0].kind}/{.metadata.ownerReferences[0].name}\')" = "$o" ]'),
      chk('원래 있던 그 Pod 들이다(다시 만들지 않았다)', '[ "$(' + K + ' get pod adopt-a adopt-b -o jsonpath=\'{range .items[*]}{.metadata.uid} {end}\')" = "$(cat /tmp/uids)" ]'),
      chk('복제본 2개를 원하는 ReplicaSet 이고 Pod 는 늘지 않았다', 'n=$(' + K + ' get pod adopt-a -o jsonpath=\'{.metadata.ownerReferences[0].name}\'); [ "$(' + K + ' get rs "$n" -o jsonpath=\'{.spec.replicas}\')" = 2 ] && [ "$(' + K + ' get pods -l app=adopt -o name | wc -l)" = 2 ]')])
# 3
b.nt('Secret 타입이 요구하는 키',
     '`/tmp/mk.sh` 는 로그인 정보를 Secret `login` 으로 만들려는 스크립트입니다. **타입을 `kubernetes.io/basic-auth` 로 지정**했는데 실행하면 거부됩니다. 이유를 읽고 스크립트를 고쳐서 Secret 이 만들어지게 하세요. 사용자 이름은 `admin`, 비밀번호는 `s3cret` 그대로여야 합니다.',
     '오류 메시지가 이 타입에 꼭 있어야 하는 키 이름을 알려 줍니다. 값은 그대로 두고 키 이름을 확인하세요.',
     "sh /tmp/mk.sh   # data[username]: Required value, data[password]: Required value\nsed -i 's/user=/username=/;s/pass=/password=/' /tmp/mk.sh\nsh /tmp/mk.sh\nkubectl get secret login -n \"$NS\"\n\n# basic-auth 타입은 username·password 키가 있는지 API 서버가 검사한다(ssh-auth 는 ssh-privatekey, tls 는 tls.crt·tls.key). Opaque 는 아무 검사도 없다",
     CLEAN + '\ncat > /tmp/mk.sh <<\'EOF\'\nkubectl create secret generic login --type=kubernetes.io/basic-auth --from-literal=user=admin --from-literal=pass=s3cret -n "$NS"\nEOF',
     [chk('Secret 이 만들어졌다', K + ' get secret login >/dev/null 2>&1'),
      chk('타입이 지정한 그대로다', '[ "$(' + K + ' get secret login -o jsonpath=\'{.type}\')" = kubernetes.io/basic-auth ]'),
      chk('이름과 비밀번호 값이 그대로 들어 있다', '[ "$(' + K + ' get secret login -o jsonpath=\'{.data.username}\' | base64 -d)" = admin ] && [ "$(' + K + ' get secret login -o jsonpath=\'{.data.password}\' | base64 -d)" = s3cret ]')])
# 4
b.nt('새 리비전을 만드는 변경은 어느 것일까',
     'Deployment `web`(Pod 1개)에 다음 네 가지를 **한 번씩** 적용하세요.\n\n1. 복제본을 2개로 늘린다\n2. Deployment 자신에 라벨 `tier=front` 를 붙인다\n3. Deployment 자신에 어노테이션 `memo=hello` 를 붙인다\n4. 컨테이너에 환경 변수 `MODE=fast` 를 넣는다\n\n모두 적용하고 롤아웃이 끝나면, `kubectl rollout history deployment/web` 에 **리비전 번호가 붙은 줄이 몇 개**인지(REVISION 머리글 줄은 빼고) 세어 그 숫자를 `/tmp/revs.txt` 에 저장하세요.',
     '롤아웃 이력은 Pod 템플릿이 바뀔 때만 늘어납니다. 어느 변경이 템플릿 안을 건드리는지 생각해 보세요.',
     'kubectl scale deployment web -n "$NS" --replicas=2\nkubectl label deployment web -n "$NS" tier=front\nkubectl annotate deployment web -n "$NS" memo=hello\nkubectl set env deployment/web -n "$NS" MODE=fast\nkubectl rollout status deployment/web -n "$NS" --timeout=90s\nkubectl rollout history deployment/web -n "$NS" | grep -c \'^[0-9]\' > /tmp/revs.txt\ncat /tmp/revs.txt\n\n# 2. 환경 변수만 Pod 템플릿을 바꿔 리비전 1 → 2 가 된다. 복제본 수, Deployment 자신의 라벨·어노테이션은 템플릿 밖이라 새 ReplicaSet 을 만들지 않는다',
     CLEAN + '\n' + K + ' create deployment web --image=nginx >/dev/null',
     [chk('복제본이 2개다', '[ "$(' + K + ' get deployment web -o jsonpath=\'{.spec.replicas}\')" = 2 ]'),
      chk('라벨과 어노테이션이 붙었다', '[ "$(' + K + ' get deployment web -o jsonpath=\'{.metadata.labels.tier}\')" = front ] && [ "$(' + K + ' get deployment web -o jsonpath=\'{.metadata.annotations.memo}\')" = hello ]'),
      chk('컨테이너에 환경 변수가 들어갔다', '[ "$(' + K + ' get deployment web -o jsonpath=\'{.spec.template.spec.containers[0].env[?(@.name=="MODE")].value}\')" = fast ]'),
      chk('적은 숫자가 실제 이력 줄 수와 같다', '[ -s /tmp/revs.txt ] && [ "$(tr -dc 0-9 < /tmp/revs.txt)" = "$(' + K + ' rollout history deployment/web | grep -c \'^[0-9]\')" ]'),
      chk('같은 변경을 두 번 하지 않았다', '[ "$(' + K + ' rollout history deployment/web | grep -c \'^[0-9]\')" = 2 ]')])
# 5
b.nt('멈춘 채 만든 Job 을 시작하기',
     'Job `report` 가 **멈춘(suspended) 상태로** 만들어져 있습니다. 확인해 보면 Pod 가 하나도 없습니다. 이 Job 을 **지우지 말고 그대로 시작**해서, 끝까지(`Complete`) 실행되게 하세요.\n\n(Job 이 끝날 때까지 `kubectl wait` 로 기다려 보세요.)',
     'Job 의 spec 에 일시 중지를 정하는 필드가 있습니다. 그 값을 바꾸면 컨트롤러가 Pod 를 만듭니다.',
     "kubectl get job report -n \"$NS\"\nkubectl patch job report -n \"$NS\" --type=merge -p '{\"spec\":{\"suspend\":false}}'\nkubectl wait --for=condition=complete job/report -n \"$NS\" --timeout=90s\nkubectl logs job/report -n \"$NS\"\n\n# suspend: true 이면 Pod 를 만들지 않고, false 로 바꾸는 순간 시작한다. 같은 Job 이라 이름·uid 가 그대로다. 실행 중 true 로 바꾸면 돌던 Pod 는 지워진다",
     CLEAN + '\ncat > /tmp/job.yaml <<\'EOF\'\napiVersion: batch/v1\nkind: Job\nmetadata:\n  name: report\nspec:\n  suspend: true\n  template:\n    spec:\n      restartPolicy: Never\n      containers:\n      - name: report\n        image: busybox\n        command: ["sh", "-c", "echo done"]\nEOF\n' + K + ' apply -f /tmp/job.yaml >/dev/null; ' + K + ' get job report -o jsonpath=\'{.metadata.uid}\' > /tmp/uid.txt',
     [chk('멈춤이 풀렸다', '[ "$(' + K + ' get job report -o jsonpath=\'{.spec.suspend}\')" != true ]'),
      chk('처음 만든 그 Job 이다', '[ "$(' + K + ' get job report -o jsonpath=\'{.metadata.uid}\')" = "$(cat /tmp/uid.txt)" ]'),
      chk('Job 이 성공으로 끝났다', '[ "$(' + K + ' get job report -o jsonpath=\'{.status.succeeded}\')" = 1 ]')])
# 6
b.nt('파일에서 지운 항목만 지우는 apply',
     'Deployment `web` 은 `/tmp/app.yaml` 을 `kubectl apply` 해서 만들었고, 그 뒤 누군가 `kubectl set env` 로 `EXTRA=hand` 를 **손으로** 넣었습니다. 지금 환경 변수는 `KEEP_ME`, `OLD_FLAG`, `EXTRA` 세 개입니다.\n\n**파일에서 `OLD_FLAG` 를 지우고 다시 apply** 해서 `OLD_FLAG` 만 없애세요. 손으로 넣은 `EXTRA` 는 남아 있어야 합니다. (`kubectl set env` 로 직접 지우지 마세요.)',
     'apply 는 지난번 적용한 내용과 이번 파일을 비교해 파일에서 빠진 것만 지웁니다. 지난번 내용은 Deployment 의 어노테이션에 저장돼 있습니다.',
     "grep -v -e OLD_FLAG -e 'value: \"on\"' /tmp/app.yaml > /tmp/app.new && mv /tmp/app.new /tmp/app.yaml\nkubectl diff -n \"$NS\" -f /tmp/app.yaml\nkubectl apply -n \"$NS\" -f /tmp/app.yaml\nkubectl get deployment web -n \"$NS\" -o jsonpath='{.spec.template.spec.containers[0].env[*].name}'\n\n# 3-way 병합: 지난번 적용분(last-applied)에 있고 이번 파일에 없는 항목만 지운다. kubectl set env 로 넣은 EXTRA 는 지난번 적용분에 없어 건드리지 않는다. kubectl replace 였다면 파일에 없는 EXTRA 도 사라진다",
     CLEAN + '\ncat > /tmp/app.yaml <<\'EOF\'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: web\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: web\n  template:\n    metadata:\n      labels:\n        app: web\n    spec:\n      containers:\n      - name: nginx\n        image: nginx\n        env:\n        - name: KEEP_ME\n          value: "1"\n        - name: OLD_FLAG\n          value: "on"\nEOF\n' + K + ' apply -f /tmp/app.yaml >/dev/null && ' + K + ' set env deployment/web EXTRA=hand >/dev/null',
     [chk('OLD_FLAG 가 파일에서 빠졌다', "! grep -v '^[[:space:]]*#' /tmp/app.yaml | grep -q OLD_FLAG && grep -v '^[[:space:]]*#' /tmp/app.yaml | grep -q KEEP_ME"),
      chk('클러스터에서 OLD_FLAG 가 없어졌다', 'e=$(' + K + ' get deployment web -o jsonpath=\'{.spec.template.spec.containers[0].env[*].name}\'); case " $e " in *" OLD_FLAG "*) exit 1;; esac; case " $e " in *" KEEP_ME "*) ;; *) exit 1;; esac'),
      chk('손으로 넣은 환경 변수는 남았다', 'case " $(' + K + ' get deployment web -o jsonpath=\'{.spec.template.spec.containers[0].env[*].name}\') " in *" EXTRA "*) ;; *) exit 1;; esac'),
      chk('apply 로 지웠다(지난번 적용분이 갱신됐다)', 'a=$(' + K + ' get deployment web -o jsonpath=\'{.metadata.annotations.kubectl\\.kubernetes\\.io/last-applied-configuration}\'); echo "$a" | grep -q KEEP_ME && ! echo "$a" | grep -q OLD_FLAG')])
# 7
b.nt('파일 이름과 다른 키로 ConfigMap 만들기',
     '`/tmp/conf/default.txt` 에 nginx 설정이 들어 있습니다. 이 파일 내용을 ConfigMap `proxy` 로 만들되, **키 이름은 `nginx.conf`** 여야 합니다(Pod 안에서 `nginx.conf` 파일로 붙일 예정). 키는 그것 하나뿐이고, 원본 파일 이름은 바꾸지 않습니다. 내용은 파일과 줄바꿈까지 한 글자도 다르지 않아야 합니다.',
     '`--from-file` 은 파일 경로 앞에 키 이름을 붙여 줄 수 있습니다.',
     "kubectl create configmap proxy -n \"$NS\" --from-file=nginx.conf=/tmp/conf/default.txt\nkubectl get configmap proxy -n \"$NS\" -o yaml\n\n# 그냥 --from-file=경로 면 키가 파일 이름(default.txt)이 된다. 키=경로 로 쓰면 내용은 파일에서 읽고 키 이름만 정한다",
     CLEAN + "\nmkdir -p /tmp/conf && printf 'server {\\n  listen 8080;\\n}\\n' > /tmp/conf/default.txt",
     [chk('ConfigMap 이 있다', K + ' get configmap proxy >/dev/null 2>&1'),
      chk('키가 정한 이름 하나뿐이다', '[ "$(' + K + ' get configmap proxy -o go-template=\'{{len .data}}\')" = 1 ] && [ -n "$(' + K + ' get configmap proxy -o jsonpath=\'{.data.nginx\\.conf}\')" ]'),
      chk('내용이 파일과 같다', K + ' get configmap proxy -o jsonpath=\'{.data.nginx\\.conf}\' > /tmp/got && cmp -s /tmp/got /tmp/conf/default.txt'),
      chk('원본 파일은 그대로 있다', '[ -s /tmp/conf/default.txt ] && [ ! -e /tmp/conf/nginx.conf ]')])
# 8
b.choice('Deployment 의 selector 를 바꾸면', 'apps/v1 Deployment 를 만든 뒤, YAML 의 `spec.selector.matchLabels` 값을 다른 것으로 고쳐서 `kubectl apply` 하면 어떻게 될까요?', '템플릿의 이미지를 바꿀 때와 같은지 생각해 보세요. Pod 와 ReplicaSet 이 이미 이 값으로 연결돼 있습니다.',
         ['거부된다. 지우고 새로 만들어야 한다', 'Pod 가 새 라벨로 바뀌며 롤링 업데이트된다', '새 라벨의 Pod 를 기존 Pod 옆에 더 만든다', '적용은 되고 다음 재시작 때 반영된다'], 0,
         'Deployment 의 `spec.selector` 는 만든 뒤 바꿀 수 없습니다. 이미 만들어진 ReplicaSet 과 Pod 가 이 값으로 연결돼 있어서 API 서버가 `field is immutable` 로 거부합니다. 바꾸려면 Deployment 를 지우고(필요하면 `--cascade=orphan` 으로 Pod 를 남기고) 다시 만듭니다.')
# 9
b.fill('환경 변수 지우기', 'Deployment `web` 의 컨테이너에서 환경 변수 `LEGACY` 만 지우는 명령을 완성하세요. 다른 변수는 그대로 두고, 빈칸에는 인자 하나가 들어갑니다.', '라벨·어노테이션 떼기와 같은 규칙을 떠올려 보세요.',
       'kubectl set env deployment/web {0}', ['LEGACY-', 'LEGACY=', '--unset LEGACY', 'LEGACY=null', '--delete LEGACY'], [0],
       '`kubectl set env` 는 `이름-` 처럼 이름 뒤에 `-` 를 붙이면 그 변수를 지웁니다(라벨·어노테이션 떼기와 같은 규칙). `LEGACY=` 는 빈 값으로 **남기는** 것이고, `LEGACY=null` 은 문자열 null 을 넣습니다. `--unset`, `--delete` 라는 옵션은 없습니다.')
# 10
b.order('멈춘 Job 을 시작해서 끝까지 확인하기', '보고서 Job 을 처음에는 멈춘 채로 만들어 두었다가, 준비가 되면 시작하고 끝까지 확인합니다. 만든 직후에는 정말 멈춰 있는지 먼저 확인하고, 마지막에는 끝날 때까지 기다립니다.', '시작 스위치를 누르기 전과 후에 각각 무엇을 확인할지 생각해 보세요.',
         ['kubectl patch 로 Job 의 suspend 를 false 로 바꾼다', 'suspend: true 인 Job YAML 을 apply 한다', 'kubectl wait 로 Job 이 complete 될 때까지 기다린다', 'kubectl get job 으로 Suspended 상태이고 Pod 가 없는 것을 확인한다'], [1, 3, 0, 2],
         '`suspend: true` 로 만들면 Job 은 Pod 없이 대기합니다. 먼저 정말 멈춰 있는지 확인하고, `suspend` 를 `false` 로 바꾸면 컨트롤러가 Pod 를 만들어 실행합니다. 마지막으로 `kubectl wait --for=condition=complete` 로 끝을 확인합니다.')

if __name__ == '__main__':
    preview(b)
