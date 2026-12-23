import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 672: k8s 컨테이너·Deployment 읽고 다루기 2 — ReplicaSet 을 만든 시각순으로 읽기(--sort-by), kubectl exec 종료 코드로 점검 스크립트,
# 재시작 횟수 순위(--sort-by 로 restartCount), 이미지를 digest 로 고정, 네이티브 사이드카(initContainers + restartPolicy: Always),
# selector 와 template 라벨이 안 맞아 거부되는 Deployment, 바꿀 수 없는 selector 를 바꿔야 할 때.
# 단원 64(컨테이너 실행·재시작·Deployment 읽기)의 퀴즈 주제를 손으로 해 보는 세트. 이미지 받기는 기다리지 않는다.
# 겹침 확인: category=k8s 의 terminal 퀘스트 제목 전체와 sibling 세트 파일(set64x~set667)의 과제 제목을 대조했다. 피한 것:
#   OOMKilled(23·339), ImagePullBackOff(23·339), logs --previous(339·654), lastState 종료 코드(339·483·500), progressDeadlineSeconds(345),
#   minReadySeconds(496), rollout pause/resume(26·496), Init 에서 멈춘 Pod(375), --all-containers(375), logs -l --prefix(487), set env(484),
#   fieldRef·재시작 컨테이너 찾기·컨테이너만 재시작·emptyDir 유지·FallbackToLogsOnError·성급한 liveness·Available(654), 문제 Pod 빼내기·입양(666).
#   1 ReplicaSet 을 만든 순서: 496 은 "지금 Pod 를 거느린 RS", 345 는 history --revision. 이름 순 목록이 시간 순이 아님을 --sort-by 로 푸는 건 없음.
#   2 exec 종료 코드 점검 스크립트: 375·519 등은 exec -c 로 명령 실행. 명령의 종료 코드가 kubectl 을 거쳐 그대로 전달되고 "Pod 없음(오류도 1)"과 구분해야 하는 건 없음.
#   3 재시작 횟수 순위: 654 는 컨테이너별 restartCount 하나 읽기. 여러 Pod 를 restartCount 로 정렬·순위 매기는 건 없음.
#   4 digest 고정: 493 은 imagePullPolicy(태그별 기본값). imageID 에서 digest 를 읽어 @sha256 로 고정하는 건 없음.
#   5 네이티브 사이드카: 375 는 일반 init 컨테이너·컨테이너 두 개, 496 은 shareProcessNamespace. restartPolicy: Always 인 init 컨테이너는 없음.
#   6 selector 불일치로 거부: 217·312 는 셀렉터 변경 불가를 퀴즈로만. 23 은 Service 셀렉터. apply 가 거부하는 Deployment 파일 고치기는 없음.
#   7 바꿀 수 없는 selector: 211/310 의 replace --force 는 Pod 대상. 이미 있는 Deployment 의 selector 를 바꿔 지우고 다시 만들기는 없음.

K = 'kubectl -n "$NS"'
# 같은 세션 네임스페이스에서 과제를 이어 풀기 때문에 앞 과제의 워크로드를 치워 쿼터(pods)를 비운다.
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/.s672_*; "
         + K + " delete deployment shop webx billing --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete pod ref pinned appsc probe-ok probe-no lab-alpha lab-beta wk-a wk-b wk-c --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; ")
RSLIST = K + " get rs -l app=shop --sort-by=.metadata.creationTimestamp -o jsonpath='{range .items[*]}{.metadata.name}{\"\\n\"}{end}'"
RSALPHA = K + " get rs -l app=shop -o jsonpath='{range .items[*]}{.metadata.name}{\"\\n\"}{end}'"
WK = K + " get pods -l app=wk -o jsonpath='{range .items[*]}{.metadata.name} {.status.containerStatuses[0].restartCount}{\"\\n\"}{end}'"
IMGID = K + " get pod ref -o jsonpath='{.status.containerStatuses[0].imageID}'"

b = SetBuilder(672, 'k8s 컨테이너·Deployment 읽고 다루기 2: ReplicaSet 만든 순서, exec 종료 코드, 재시작 순위, digest 고정, 사이드카, 거부되는 selector',
               'ReplicaSet 을 만든 순서대로 읽기, kubectl exec 의 종료 코드로 점검 스크립트 만들기, 재시작이 많은 Pod 순위 매기기, 이미지를 digest 로 고정하기, 앱보다 먼저 뜨고 함께 도는 네이티브 사이드카, selector 가 맞지 않아 거부되는 Deployment 고치기, 바꿀 수 없는 selector 를 바꿔야 할 때를 직접 해 봅니다.',
               'k8s', 'k8s', 64, 287, '🧭',
               [{"title": "Deployment", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"}, {"title": "사이드카 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/"}, {"title": "이미지", "url": "https://kubernetes.io/docs/concepts/containers/images/"}, {"title": "kubectl 치트 시트", "url": "https://kubernetes.io/docs/reference/kubectl/quick-reference/"}], 672)

# 1
b.nt('ReplicaSet 을 만든 순서대로 읽기',
     'Deployment `shop` 은 설정을 여러 번 바꿔 배포해서 **ReplicaSet 이 여러 개** 쌓여 있습니다(라벨 `app=shop`, 지금은 복제본 0 이라 Pod 는 없습니다). `kubectl get rs` 의 목록은 이름 순서라 만든 순서와 다릅니다.\n\n**가장 먼저 만들어진 것부터 가장 나중 것까지** ReplicaSet 이름을 한 줄에 하나씩 `/tmp/rs_order.txt` 에 저장하세요(`replicaset.apps/` 같은 앞부분이 붙어도 됩니다).',
     '객체의 메타데이터에는 만든 시각이 들어 있습니다. kubectl 의 get 은 어떤 필드든 골라 정렬해 주는 옵션이 있고, 기본 정렬은 오름차순입니다.',
     "kubectl get rs -n $NS -l app=shop\nkubectl get rs -n $NS -l app=shop --sort-by=.metadata.creationTimestamp -o name | sed 's#.*/##' > /tmp/rs_order.txt\ncat /tmp/rs_order.txt\n\n# 이름은 해시라서 이름 순서는 만든 순서와 관계가 없다. creationTimestamp 로 정렬하면 옛것 -> 새것 순이다. 맨 끝이 지금의 ReplicaSet",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: shop\n  labels:\n    app: shop\nspec:\n  replicas: 0\n  selector:\n    matchLabels:\n      app: shop\n  template:\n    metadata:\n      labels:\n        app: shop\n    spec:\n      containers:\n      - name: main\n        image: busybox\n        command: [\"sleep\", \"3600\"]\n        env:\n        - name: REV\n          value: \"1\"\nEOF\n"
     + "for i in 2 3 4 5; do sleep 1; " + K + " set env deployment/shop REV=$i >/dev/null; done\n"
     + "n=6; sleep 1; while [ \"$(" + RSLIST + ")\" = \"$(" + RSALPHA + ")\" ] && [ $n -lt 12 ]; do sleep 1; " + K + " set env deployment/shop REV=$n >/dev/null; n=$((n+1)); sleep 1; done",
     [chk('파일을 저장했다', '[ -s /tmp/rs_order.txt ]'),
      chk('ReplicaSet 이 하나도 빠지지 않고 한 번씩만 들어 있다', 'sed "s#.*/##" /tmp/rs_order.txt | awk \'NF{print $1}\' | sort > /tmp/.s672_got; (' + RSLIST + ') | sort > /tmp/.s672_set; [ -s /tmp/.s672_set ] && cmp -s /tmp/.s672_got /tmp/.s672_set'),
      chk('오래된 것에서 새것 순서다', 'sed "s#.*/##" /tmp/rs_order.txt | awk \'NF{print $1}\' > /tmp/.s672_got; (' + RSLIST + ') > /tmp/.s672_want; cmp -s /tmp/.s672_got /tmp/.s672_want')])
# 2
b.nt('exec 의 종료 코드로 점검 스크립트 만들기',
     'Pod `probe-ok` 와 `probe-no` 가 떠 있습니다(Running 이 될 때까지 기다리세요). `probe-ok` 에만 파일 `/tmp/ready` 가 있습니다. Pod 이름을 첫 인자로 받는 스크립트 `/tmp/check.sh` 를 만들어 주세요.\n\n- 그 Pod 에 `/tmp/ready` 가 **있으면**: `ready` 를 출력하고 종료 코드 0\n- Pod 는 있는데 파일이 **없으면**: `not ready` 를 출력하고 종료 코드 1\n- **그런 Pod 가 없으면**: `missing` 을 출력하고 종료 코드 2\n\n채점은 세 경우를 모두 실행해 봅니다. Pod 이름을 스크립트에 박아 넣으면 안 됩니다.',
     '`kubectl exec` 는 컨테이너 안 명령의 종료 코드를 그대로 돌려줍니다. 그런데 Pod 이름이 틀려서 kubectl 자신이 실패한 경우에도 종료 코드가 1 입니다. 두 경우를 가르려면 exec 하기 전에 Pod 가 있는지부터 물어봐야 합니다.',
     "cat > /tmp/check.sh <<'EOF'\nkubectl -n \"$NS\" get pod \"$1\" >/dev/null 2>&1 || { echo missing; exit 2; }\nif kubectl -n \"$NS\" exec \"$1\" -- test -f /tmp/ready; then\n  echo ready\nelse\n  echo \"not ready\"; exit 1\nfi\nEOF\nkubectl wait --for=condition=Ready pod/probe-ok pod/probe-no -n $NS --timeout=120s\nsh /tmp/check.sh probe-ok; echo \"rc=$?\"\nsh /tmp/check.sh probe-no; echo \"rc=$?\"\nsh /tmp/check.sh ghost; echo \"rc=$?\"\n\n# test -f 가 실패하면 exec 도 1, 없는 Pod 이름으로 exec 해도 1 이다. 그래서 Pod 가 있는지 get 으로 먼저 거른다",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: probe-ok\nspec:\n  containers:\n  - name: main\n    image: busybox\n    command: [\"sh\", \"-c\", \"touch /tmp/ready; sleep 3600\"]\n---\napiVersion: v1\nkind: Pod\nmetadata:\n  name: probe-no\nspec:\n  containers:\n  - name: main\n    image: busybox\n    command: [\"sleep\", \"3600\"]\n---\napiVersion: v1\nkind: Pod\nmetadata:\n  name: lab-alpha\nspec:\n  containers:\n  - name: main\n    image: busybox\n    command: [\"sh\", \"-c\", \"touch /tmp/ready; sleep 3600\"]\n---\napiVersion: v1\nkind: Pod\nmetadata:\n  name: lab-beta\nspec:\n  containers:\n  - name: main\n    image: busybox\n    command: [\"sleep\", \"3600\"]\nEOF\n",
     [chk('스크립트가 있고 Pod 이름을 박아 넣지 않았다', '[ -s /tmp/check.sh ] && ! grep -Eq "probe-|lab-" /tmp/check.sh && grep -q "exec" /tmp/check.sh'),
      chk('파일이 있는 Pod 는 출력과 종료 코드가 맞다', 'o=$(sh /tmp/check.sh probe-ok 2>/dev/null); r=$?; [ "$o" = ready ] && [ $r -eq 0 ]'),
      chk('파일이 없는 Pod 는 출력과 종료 코드가 맞다', 'o=$(sh /tmp/check.sh probe-no 2>/dev/null); r=$?; [ "$o" = "not ready" ] && [ $r -eq 1 ]'),
      chk('다른 이름의 Pod 들도 맞게 가린다', 'kubectl -n "$NS" wait --for=condition=Ready pod/lab-alpha pod/lab-beta --timeout=5 >/dev/null 2>&1; o=$(sh /tmp/check.sh lab-alpha 2>/dev/null); r=$?; [ "$o" = ready ] && [ $r -eq 0 ] || exit 1; o=$(sh /tmp/check.sh lab-beta 2>/dev/null); r=$?; [ "$o" = "not ready" ] && [ $r -eq 1 ]'),
      chk('없는 Pod 는 출력과 종료 코드가 맞다', 'o=$(sh /tmp/check.sh no-such-pod-672 2>/dev/null); r=$?; [ "$o" = missing ] && [ $r -eq 2 ]')])
# 3
b.nt('재시작이 많은 Pod 순위 매기기',
     'Pod `wk-a`, `wk-b`, `wk-c`(라벨 `app=wk`)는 각각 **시작 때 서로 다른 횟수(0~2번)만큼 죽었다가** 다시 떠서 지금은 안정적으로 실행 중입니다. 재시작이 끝날 때까지 20~40초 정도 기다리세요(`kubectl get pods -l app=wk` 의 RESTARTS 가 더 늘지 않을 때).\n\n재시작 횟수가 **많은 Pod 부터** 순서대로, 한 줄에 `이름 횟수` 형식으로 `/tmp/ranking.txt` 에 저장하세요. 그리고 1등 Pod 의 이름만 `/tmp/worst.txt` 에 저장하세요.',
     '정렬 기준 필드는 Pod 상태 안 컨테이너 상태 목록에 있습니다. get 의 정렬 옵션은 오름차순이라, 결과를 거꾸로 뒤집거나 정렬을 다른 도구에 맡겨도 됩니다. 이름과 횟수를 함께 뽑으려면 jsonpath 의 range 를 쓰세요.',
     "for i in $(seq 1 60); do [ \"$(kubectl get pods -n $NS -l app=wk -o jsonpath='{range .items[*]}{.status.containerStatuses[0].restartCount}{\"\\n\"}{end}' | sort -n | tail -1)\" -ge 2 ] && break; sleep 2; done\nsleep 3\nkubectl get pods -n $NS -l app=wk\nkubectl get pods -n $NS -l app=wk -o jsonpath='{range .items[*]}{.metadata.name} {.status.containerStatuses[0].restartCount}{\"\\n\"}{end}' | sort -k2,2nr > /tmp/ranking.txt\ncat /tmp/ranking.txt\nawk 'NR==1{print $1}' /tmp/ranking.txt > /tmp/worst.txt\n\n# get --sort-by 로 오름차순 정렬한 뒤 거꾸로 뒤집어도 된다. RESTARTS 열만 눈으로 읽으면 어느 Pod 가 몇 번인지 옮겨 적다 틀리기 쉽다",
     CLEAN + "mk() { sed \"s/@NAME@/$1/; s/@NUM@/$2/\" <<'EOF' | " + K + " apply -f - >/dev/null\napiVersion: v1\nkind: Pod\nmetadata:\n  name: @NAME@\n  labels:\n    app: wk\nspec:\n  containers:\n  - name: main\n    image: busybox\n    command: [\"sh\", \"-c\", \"n=$(cat /d/n 2>/dev/null || echo 0); if [ $n -lt @NUM@ ]; then echo $((n+1)) > /d/n; exit 1; fi; sleep 3600\"]\n    volumeMounts:\n    - name: d\n      mountPath: /d\n  volumes:\n  - name: d\n    emptyDir: {}\nEOF\n}\n"
     + "r=$(( $(date +%s) % 3 )); mk wk-a $r; mk wk-b $(( (r+1) % 3 )); mk wk-c $(( (r+2) % 3 ))\n",
     [chk('Pod 들의 재시작이 끝났다', 'm=$(' + WK + ' | sort -k2,2nr | awk \'NR==1{print $2}\'); [ "$m" = 2 ]'),
      chk('순위 파일이 많은 쪽부터 이름과 횟수를 담고 있다', '(' + WK + ' | sort -k2,2nr) > /tmp/.s672_want; awk \'NF{print $1, $2}\' /tmp/ranking.txt > /tmp/.s672_got; [ -s /tmp/.s672_want ] && cmp -s /tmp/.s672_got /tmp/.s672_want'),
      chk('1등 Pod 이름을 따로 저장했다', 'w=$(' + WK + ' | sort -k2,2nr | awk \'NR==1{print $1}\'); [ -n "$w" ] && [ "$(tr -d "[:space:]" < /tmp/worst.txt)" = "$w" ]')])
# 4
b.nt('이미지를 digest 로 고정하기',
     'Pod `ref` 는 `busybox` 를 태그 없이 받아 실행 중입니다(Running 이 될 때까지 기다리세요). 태그는 나중에 다른 이미지를 가리킬 수 있으니, **지금 `ref` 가 실제로 쓰는 이미지**를 digest 로 고정해서 쓰려고 합니다.\n\n1. `ref` 가 쓰는 이미지의 digest(`sha256:` 뒤의 해시) 를 읽어 `/tmp/digest.txt` 에 저장하세요(`sha256:` 는 있어도 없어도 됩니다).\n2. 같은 이미지를 **digest 로 지정해서** Pod `pinned` 를 만들고(명령 `sleep 3600`) Running 이 될 때까지 기다리세요.',
     'Pod 의 상태에는 컨테이너가 실제로 쓰는 이미지의 식별자(`imageID`)가 있고, 그 끝에 digest 가 붙어 있습니다. 이미지 이름 뒤에 태그 대신 digest 를 붙이는 문법은 이름과 해시 사이 구분 문자가 태그와 다릅니다.',
     "kubectl wait --for=condition=Ready pod/ref -n $NS --timeout=120s\nkubectl get pod ref -n $NS -o jsonpath='{.status.containerStatuses[0].imageID}'; echo\nD=$(kubectl get pod ref -n $NS -o jsonpath='{.status.containerStatuses[0].imageID}' | sed 's/.*@//')\necho \"$D\" > /tmp/digest.txt\nkubectl run pinned -n $NS --image=\"busybox@$D\" -- sleep 3600\nkubectl wait --for=condition=Ready pod/pinned -n $NS --timeout=120s\nkubectl get pod pinned -n $NS -o jsonpath='{.spec.containers[0].image}'\n\n# 태그는 옮겨 갈 수 있지만 digest 는 이미지 내용의 해시라 항상 같은 이미지를 가리킨다",
     CLEAN + K + " run ref --image=busybox -- sleep 3600 >/dev/null",
     [chk('digest 를 저장했다', 'D=$(' + IMGID + ' | sed "s/.*@//; s/^sha256://"); [ -n "$D" ] && [ "$(tr -d "[:space:]" < /tmp/digest.txt | sed "s/^sha256://")" = "$D" ]'),
      chk('pinned 의 이미지가 digest 로 지정돼 있다', 'D=$(' + IMGID + ' | sed "s/.*@//; s/^sha256://"); [ -n "$D" ] && ' + K + ' get pod pinned -o jsonpath="{.spec.containers[0].image}" | grep -q "@sha256:$D\\$"'),
      chk('pinned 가 busybox 이미지이고 Running 이다', K + ' get pod pinned -o jsonpath="{.spec.containers[0].image}" | grep -q busybox && [ "$(' + K + ' get pod pinned -o jsonpath="{.status.phase}")" = Running ]')])
# 5
b.nt('앱보다 먼저 뜨는 네이티브 사이드카',
     'Pod `appsc` 를 만들어 주세요. 컨테이너 둘이 `/logs` 에 마운트한 **emptyDir** 을 함께 씁니다.\n\n- 앱 컨테이너 `app`(이미지 `busybox`): 1초마다 `hello` 한 줄을 `/logs/app.log` 에 이어 쓴다. 앱은 **일반 컨테이너**(`containers`)에 둔다.\n- 사이드카 `shipper`(이미지 `busybox`): `/logs/app.log` 를 따라 읽으며(tail) 그대로 자기 로그로 내보낸다. 앱보다 **먼저 시작**하고 Pod 가 사는 동안 계속 도는 **네이티브 사이드카**로 만든다.\n\nPod 가 Running 이 되고 `kubectl logs appsc -c shipper` 에 `hello` 가 보일 때까지 기다린 뒤 끝내세요.',
     '네이티브 사이드카는 `containers` 가 아니라 init 컨테이너 목록에 두고, 끝나길 기다리지 않고 계속 돌게 하는 필드를 하나 붙입니다(`kubectl explain pod.spec.initContainers` 에서 찾으세요). 사이드카가 먼저 뜰 때는 로그 파일이 아직 없을 수 있다는 점을 tail 옵션으로 견뎌야 합니다.',
     "cat > /tmp/appsc.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: appsc\nspec:\n  initContainers:\n  - name: shipper\n    image: busybox\n    restartPolicy: Always\n    command: [\"sh\", \"-c\", \"tail -F /logs/app.log\"]\n    volumeMounts:\n    - name: logs\n      mountPath: /logs\n  containers:\n  - name: app\n    image: busybox\n    command: [\"sh\", \"-c\", \"while true; do echo hello >> /logs/app.log; sleep 1; done\"]\n    volumeMounts:\n    - name: logs\n      mountPath: /logs\n  volumes:\n  - name: logs\n    emptyDir: {}\nEOF\nkubectl apply -n $NS -f /tmp/appsc.yaml\nkubectl wait --for=condition=Ready pod/appsc -n $NS --timeout=120s\nsleep 3\nkubectl logs appsc -n $NS -c shipper | tail -3\n\n# init 컨테이너에 restartPolicy: Always 를 붙이면 앱 컨테이너보다 먼저 시작하고 Pod 가 끝날 때까지 도는 사이드카가 된다. tail -F 는 파일이 나중에 생겨도 기다린다",
     CLEAN,
     [chk('Pod 가 Running 이다', '[ "$(' + K + ' get pod appsc -o jsonpath="{.status.phase}")" = Running ]'),
      chk('사이드카 설정이 맞다', '[ "$(' + K + ' get pod appsc -o jsonpath=\'{.spec.initContainers[?(@.name=="shipper")].restartPolicy}\')" = Always ] && [ "$(' + K + ' get pod appsc -o jsonpath="{.spec.containers[*].name}")" = app ]'),
      chk('사이드카가 로그 파일을 읽도록 만들었다', K + ' get pod appsc -o jsonpath=\'{.spec.initContainers[?(@.name=="shipper")].command}{.spec.initContainers[?(@.name=="shipper")].args}\' | grep -q "/logs/app.log"'),
      chk('앱 컨테이너가 파일에 hello 를 쓰고 있다', K + ' exec appsc -c app -- cat /logs/app.log | grep -q hello'),
      chk('사이드카 로그에 앱이 쓴 hello 가 나온다', K + ' logs appsc -c shipper | grep -q hello'),
      chk('파일에 새로 쓴 줄이 사이드카 로그로 따라 나온다', 'm=mk$(date +%s)$$; ' + K + ' exec appsc -c app -- sh -c "echo $m >> /logs/app.log" && sleep 2 && ' + K + ' logs appsc -c shipper | grep -q "$m"')])
# 6
b.nt('apply 가 거부하는 Deployment 파일 고치기',
     '`/tmp/web.yaml` 은 Deployment `webx`(복제본 2, 라벨 `tier=backend`, 환경 변수 `MODE=prod`)를 만드는 파일인데 `kubectl apply -f /tmp/web.yaml` 이 거부됩니다. 오류 메시지를 읽고 **파일을 고쳐서** apply 하세요.\n\n복제본 수·라벨·환경 변수·명령은 파일에 적힌 대로 유지해야 합니다. Deployment 를 다른 방법으로 새로 만들면 안 됩니다.',
     '오류 메시지가 어느 두 필드가 맞지 않는다고 알려 줍니다. Deployment 는 자기가 관리할 Pod 를 셀렉터로 고르는데, 그 Pod 를 만드는 템플릿의 라벨과 어긋나면 안 됩니다. 어느 쪽을 고쳐도 됩니다.',
     "kubectl apply -n $NS -f /tmp/web.yaml   # selector does not match template labels\nsed -i 's/app: webapp/app: web/' /tmp/web.yaml\nkubectl apply -n $NS -f /tmp/web.yaml\nkubectl get deploy webx -n $NS\n\n# spec.selector.matchLabels 의 모든 라벨이 spec.template.metadata.labels 에 있어야 한다. 그래야 Deployment 가 자기가 만든 Pod 를 알아본다",
     CLEAN + "cat > /tmp/web.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: webx\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: web\n  template:\n    metadata:\n      labels:\n        app: webapp\n        tier: backend\n    spec:\n      containers:\n      - name: main\n        image: busybox\n        command: [\"sleep\", \"3600\"]\n        env:\n        - name: MODE\n          value: prod\nEOF\n",
     [chk('Deployment 가 만들어졌다', K + ' get deployment webx -o name | grep -q webx'),
      chk('셀렉터와 템플릿 라벨이 맞는다', 's=$(' + K + ' get deployment webx -o jsonpath="{.spec.selector.matchLabels.app}"); [ -n "$s" ] && [ "$s" = "$(' + K + ' get deployment webx -o jsonpath="{.spec.template.metadata.labels.app}")" ]'),
      chk('파일에 적힌 설정이 그대로다', '[ "$(' + K + ' get deployment webx -o jsonpath="{.spec.replicas}")" = 2 ] && [ "$(' + K + ' get deployment webx -o jsonpath="{.spec.template.metadata.labels.tier}")" = backend ] && [ "$(' + K + ' get deployment webx -o jsonpath=\'{.spec.template.spec.containers[0].env[?(@.name=="MODE")].value}\')" = prod ] && ' + K + ' get deployment webx -o jsonpath="{.spec.template.spec.containers[0].command}" | grep -q sleep'),
      chk('파일 자체가 이제 거부되지 않는다', K + ' apply -f /tmp/web.yaml --dry-run=server >/dev/null 2>&1')])
# 7
b.nt('바꿀 수 없는 selector 를 바꿔야 할 때',
     'Deployment `billing` 이 selector `app=billing` 으로 떠 있습니다. 새 버전 파일 `/tmp/billing.yaml` 은 selector 와 Pod 라벨을 `app=billing-v2` 로 바꾸고 복제본을 2 로 늘렸습니다. 그런데 `kubectl apply -f /tmp/billing.yaml` 을 하면 거부됩니다.\n\n**파일은 그대로 두고**, 클러스터의 `billing` 이 파일과 같아지게 만드세요(새 Deployment 가 만들어지는 것을 감수합니다).',
     '이미 만들어진 Deployment 의 selector 는 수정할 수 없다는 오류가 납니다. 고칠 수 없는 필드를 바꾸려면 오브젝트를 새로 만들어야 합니다. 지우고 다시 apply 하거나, 한 번에 지우고 만드는 replace 옵션이 있습니다.',
     "kubectl apply -n $NS -f /tmp/billing.yaml   # field is immutable\nkubectl delete deployment billing -n $NS\nkubectl apply -n $NS -f /tmp/billing.yaml\nkubectl get deploy billing -n $NS -o jsonpath='{.spec.selector.matchLabels}'\n\n# 대신 kubectl replace --force -f 로 한 번에 지우고 다시 만들 수도 있다. 옛 Pod 는 잠깐 남았다 정리된다(서비스 중단이 문제면 이름을 바꿔 새로 띄우고 트래픽을 옮기는 방법을 쓴다)",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: billing\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: billing\n  template:\n    metadata:\n      labels:\n        app: billing\n    spec:\n      containers:\n      - name: main\n        image: busybox\n        command: [\"sleep\", \"3600\"]\nEOF\n"
     + K + " get deployment billing -o jsonpath='{.metadata.uid}' > /tmp/.s672_uid\n"
     + "cat > /tmp/billing.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: billing\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: billing-v2\n  template:\n    metadata:\n      labels:\n        app: billing-v2\n    spec:\n      containers:\n      - name: main\n        image: busybox\n        command: [\"sleep\", \"3600\"]\nEOF\n",
     [chk('파일이 처음 그대로 새 selector 를 담고 있다', 'grep -q "app: billing-v2" /tmp/billing.yaml && ! grep -Eq "app: billing$" /tmp/billing.yaml'),
      chk('billing 의 selector 가 새 값이다', '[ "$(' + K + ' get deployment billing -o jsonpath="{.spec.selector.matchLabels.app}")" = billing-v2 ]'),
      chk('옛 Deployment 가 아니라 새로 만든 것이다', 'u=$(' + K + ' get deployment billing -o jsonpath="{.metadata.uid}"); [ -n "$u" ] && [ -s /tmp/.s672_uid ] && [ "$u" != "$(cat /tmp/.s672_uid)" ]'),
      chk('복제본 수까지 파일과 같다', '[ "$(' + K + ' get deployment billing -o jsonpath="{.spec.replicas}")" = 2 ] && ' + K + ' apply -f /tmp/billing.yaml --dry-run=server >/dev/null 2>&1')])
# 8
b.choice('네이티브 사이드카는 일반 컨테이너와 무엇이 다를까', '로그를 내보내는 사이드카를 `initContainers` 에 두고 `restartPolicy: Always` 를 붙였습니다. 이렇게 만든 사이드카에 대한 설명으로 **알맞은** 것은?', '5번 실습에서 사이드카가 어느 목록에 있었는지, 앱 컨테이너와 시작·종료 순서가 어땠는지 떠올려 보세요.',
         ['앱보다 먼저 시작해 계속 돌고, 앱이 끝난 뒤 종료된다', '일반 init 컨테이너처럼 스스로 끝나야만 앱 컨테이너가 시작된다', '앱 컨테이너와 같은 순간에 시작하고, 먼저 끝나도 Pod 는 영향이 없다', '앱 컨테이너가 모두 끝난 뒤에야 마무리 작업으로 한 번 실행된다'], 0,
         '`initContainers` 안의 항목에 `restartPolicy: Always` 를 붙이면 네이티브 사이드카입니다. 일반 init 컨테이너처럼 순서대로 시작하지만 끝나기를 기다리지 않고(시작·준비가 되면 다음으로 넘어가고) 계속 돌며, 죽으면 다시 시작되고, 앱 컨테이너들이 끝난 뒤에 종료됩니다. 일반 init 컨테이너(정책 없음)는 끝나야 다음으로 넘어갑니다.')
# 9
b.fill('이미지를 digest 로 고정하는 문법', '태그 대신 **digest 로 이미지를 고정**하려고 합니다. 이미지 이름과 해시 사이에 들어갈 구분 문자를 고르세요.', '태그는 이름 뒤에 콜론을 붙입니다. 해시로 지정할 때는 다른 문자를 씁니다.',
       'image: busybox{0}sha256:0123abcd...', ['@', ':', '/', '=', '#'], [0],
       '이미지는 `이름:태그` 또는 `이름@sha256:해시` 로 지정합니다. 콜론은 태그 구분이라 해시 앞에 쓰면 태그 이름이 `sha256:...` 인 이미지를 찾습니다. 슬래시는 레지스트리·저장소 경로를 나누는 문자이고 `=` 와 `#` 은 이미지 이름 문법에 없습니다.')
# 10
b.order('바꿀 수 없는 selector 를 바꾸는 순서', '이미 떠 있는 Deployment 의 selector 를 새 값으로 바꾸려고 합니다. 일하는 중에 실패가 나지 않도록, 먼저 **지금 selector 가 무엇인지 확인해야** 어떤 값으로 바꿀지 정할 수 있으니 확인이 파일 수정보다 앞섭니다. 파일은 지우기 전에 미리 고쳐 두고, 지운 직후 다시 만들어서 마칩니다. 일어나야 하는 순서로 놓으세요.', '읽어서 확인하는 일, 파일을 고치는 일, 기존 것을 없애는 일, 새로 만드는 일, 결과를 보는 일을 구분해 보세요.',
         ['kubectl rollout status 로 새 Deployment 의 Pod 가 모두 준비됐는지 본다', 'kubectl apply -f 로 고친 파일을 다시 적용해 새로 만든다', 'kubectl get deployment -o yaml 로 지금의 selector 와 Pod 라벨을 확인한다', 'kubectl delete deployment 로 기존 Deployment 를 지운다', '파일의 selector 와 템플릿 라벨을 새 값으로 함께 고친다'], [2, 4, 3, 1, 0],
         '지금 값을 확인하고 파일을 먼저 고쳐 둔 다음, 기존 Deployment 를 지우고 곧바로 apply 로 새로 만듭니다(selector 는 수정할 수 없어 지우지 않으면 apply 가 거부됩니다). 마지막에 rollout status 로 새 Pod 가 준비됐는지 확인합니다. 파일을 미리 고쳐 두면 지운 뒤 서비스가 멈춰 있는 시간이 짧아집니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: EX + '''kubectl wait --for=condition=Ready pod/ref -n $NS --timeout=120s

# Image ID 줄의 @ 뒤가 digest 다
kubectl describe pod ref -n $NS | grep 'Image ID'

echo sha256:9ae97d36d26566ff84e8893c64a6dc4fe8ca6d1144bf5b87b2b85a32def253c7 > /tmp/digest.txt

# 태그 자리의 : 대신 @ 로 digest 를 붙인다
kubectl run pinned -n $NS --image=busybox@sha256:9ae97d36d26566ff84e8893c64a6dc4fe8ca6d1144bf5b87b2b85a32def253c7 -- sleep 3600
kubectl wait --for=condition=Ready pod/pinned -n $NS --timeout=120s

# 태그는 옮겨 갈 수 있지만 digest 는 이미지 내용의 해시라 항상 같은 이미지를 가리킨다''',
})

if __name__ == '__main__':
    preview(b)
