import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 654: k8s 컨테이너 재시작 읽고 다루기 — Downward API 환경 변수(fieldRef), 컨테이너별 restartCount, 컨테이너만 재시작(Pod 는 그대로),
# 재시작해도 남는 emptyDir, 종료 메시지를 로그에서 가져오기(FallbackToLogsOnError), 성급한 liveness 고치기, Deployment 의 Available 조건 읽기.
# 단원 64(컨테이너 실행·재시작·Deployment 읽기)의 퀴즈 주제를 손으로 해 보는 세트. 이미지 받기는 기다리지 않는다.
# 겹침 확인: category=k8s 의 terminal 퀘스트 제목 전체(세트 6~647)를 대조했다. 각 과제가 새로운 이유:
#   1 fieldRef 환경 변수: 22 는 Pod 이름 하나, 489 는 downwardAPI 볼륨(라벨 파일), 494 는 resourceFieldRef. 여기는 IP·노드·네임스페이스·라벨을 env 로 받고 실제 값까지 대조.
#   2 컨테이너별 restartCount: 375 는 init 컨테이너 원인 찾기, 339/483/500 은 lastState·종료 코드. 둘 중 재시작하는 컨테이너를 restartCount 로 찾는 건 없음.
#   3 kill 1 로 컨테이너만 재시작: 233/483 의 restartPolicy 는 Never/OnFailure 관찰, 26 의 종료 안전 처리와 다름. Pod UID 가 그대로인지(재생성이 아닌지)를 채점하는 건 없음.
#   4 재시작해도 남는 emptyDir: 13 은 컨테이너 간 공유, 494 는 Memory 매체. 재시작 사이의 상태 유지는 없음.
#   5 FallbackToLogsOnError: 493 은 terminationMessagePath(파일에 쓰기). 정책으로 로그 꼬리를 메시지로 쓰는 건 없음.
#   6 성급한 liveness: 23 은 프로브 경로 오타, 493 은 tcpSocket, 487 은 startupProbe 개념 일부. 앱 기동 시간에 맞춰 지연·임계값을 맞추는 건 없음.
#   7 Deployment 조건 읽기: 345 는 progressDeadlineSeconds·rollout status. Available 조건의 status·reason 을 jsonpath 필터로 읽는 건 없음.

K = 'kubectl -n "$NS"'
# 같은 세션 네임스페이스에서 과제를 이어 풀기 때문에, 앞 과제에서 남은 워크로드를 치워 쿼터(pods·limits.cpu)를 비운다.
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/.keeper_uid; "
         + K + " delete deployment slowapp api --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete pod whoami duo keeper retry crashy --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; ")
DELP = lambda n: K + f" delete pod {n} --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; "
RC = lambda n, i=0: K + f" get pod {n} -o jsonpath='{{.status.containerStatuses[{i}].restartCount}}'"

b = SetBuilder(654, 'k8s 컨테이너 재시작 읽고 다루기: fieldRef 환경 변수, 컨테이너별 restartCount, 컨테이너만 재시작, 재시작해도 남는 emptyDir, 종료 메시지 로그 가져오기, 성급한 liveness, Available 조건',
               '재시작은 Pod 가 아니라 컨테이너가 다시 뜨는 일입니다. Pod 자신의 IP·노드·라벨을 환경 변수로 받기, 컨테이너가 둘인 Pod 에서 재시작하는 쪽 찾기, Pod 는 그대로 두고 컨테이너만 재시작시키기, 재시작해도 남는 emptyDir 쓰기, 종료 이유를 로그에서 가져오는 terminationMessagePolicy, 앱이 뜨기 전에 죽이는 성급한 liveness 고치기, Deployment 의 Available 조건 읽기를 직접 해 봅니다.',
               'k8s', 'k8s', 64, 283, '🔁',
               [{"title": "Downward API", "url": "https://kubernetes.io/docs/concepts/workloads/pods/downward-api/"}, {"title": "Pod 수명 주기", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/"}, {"title": "프로브 설정", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/"}, {"title": "Deployment 상태", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#deployment-status"}], 654)

# 1
b.nt('Pod 자신의 정보를 환경 변수로 받기 (fieldRef)',
     'Pod `whoami` 를 만들어 주세요(이미지 `busybox`, 명령 `sleep 3600`). 라벨은 `app=hello` 이고, 컨테이너가 아래 **환경 변수 4개**를 Pod 정보에서 받아야 합니다. 값을 직접 적으면 안 됩니다.\n\n- `POD_IP`: 이 Pod 의 IP\n- `NODE_NAME`: 이 Pod 가 올라간 노드 이름\n- `POD_NS`: 이 Pod 의 네임스페이스\n- `APP`: 이 Pod 의 라벨 `app` 의 값\n\nPod 가 Running 이 될 때까지 기다린 뒤 끝내세요.',
     '환경 변수의 `valueFrom` 아래에 Pod 의 필드를 가리키는 항목이 있습니다. 경로는 `kubectl explain pod.spec.containers.env.valueFrom.fieldRef` 와 참고 문서의 표에서 찾으세요. 라벨은 키를 대괄호로 지정하는 경로가 따로 있습니다.',
     "cat > /tmp/whoami.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: whoami\n  labels:\n    app: hello\nspec:\n  containers:\n  - name: main\n    image: busybox\n    command: [\"sleep\", \"3600\"]\n    env:\n    - name: POD_IP\n      valueFrom:\n        fieldRef:\n          fieldPath: status.podIP\n    - name: NODE_NAME\n      valueFrom:\n        fieldRef:\n          fieldPath: spec.nodeName\n    - name: POD_NS\n      valueFrom:\n        fieldRef:\n          fieldPath: metadata.namespace\n    - name: APP\n      valueFrom:\n        fieldRef:\n          fieldPath: metadata.labels['app']\nEOF\nkubectl apply -n $NS -f /tmp/whoami.yaml\nkubectl wait --for=condition=Ready pod/whoami -n $NS --timeout=120s\nkubectl exec whoami -n $NS -- printenv POD_IP NODE_NAME POD_NS APP\n\n# fieldRef 는 Pod 가 만들어진 뒤에야 알 수 있는 값(IP, 노드)을 컨테이너에 넣어 준다. 컨테이너가 시작될 때 한 번 정해지므로 이후 라벨이 바뀌어도 env 는 그대로다(파일로 받는 downwardAPI 볼륨은 갱신된다)",
     CLEAN + DELP('whoami'),
     [chk('Pod 가 Running 이다', '[ "$(' + K + ' get pod whoami -o jsonpath="{.status.phase}")" = Running ]'),
      chk('라벨 app=hello 가 있다', '[ "$(' + K + ' get pod whoami -o jsonpath="{.metadata.labels.app}")" = hello ]'),
      chk('네 환경 변수 모두 Pod 정보에서 받는다', 'for n in POD_IP NODE_NAME POD_NS APP; do p=$(' + K + " get pod whoami -o jsonpath=\"{.spec.containers[0].env[?(@.name==\\\"$n\\\")].valueFrom.fieldRef.fieldPath}\"); [ -n \"$p\" ] || exit 1; done"),
      chk('IP 환경 변수가 Pod 의 실제 IP 와 같다', 'v=$(' + K + ' exec whoami -- printenv POD_IP) && [ -n "$v" ] && [ "$v" = "$(' + K + ' get pod whoami -o jsonpath="{.status.podIP}")" ]'),
      chk('네임스페이스·라벨 값이 맞다', '[ "$(' + K + ' exec whoami -- printenv POD_NS)" = "$NS" ] && [ "$(' + K + ' exec whoami -- printenv APP)" = hello ]'),
      chk('노드 이름 환경 변수가 실제 노드와 같다', 'v=$(' + K + ' exec whoami -- printenv NODE_NAME) && [ -n "$v" ] && [ "$v" = "$(' + K + ' get pod whoami -o jsonpath="{.spec.nodeName}")" ]')])
# 2
b.nt('컨테이너가 둘인 Pod 에서 재시작하는 쪽 찾기',
     'Pod `duo` 는 컨테이너가 둘이고, 그중 **하나만** 계속 죽었다 다시 뜹니다. 어느 쪽인지 찾아서 아래 두 파일에 저장하세요.\n\n- `/tmp/crasher.txt`: 재시작하는 **컨테이너 이름**\n- `/tmp/restarts.txt`: 그 컨테이너의 **재시작 횟수**(숫자만, 1 이상)\n\n재시작이 한 번 이상 일어날 때까지 기다린 뒤 확인하세요(수십 초 걸릴 수 있습니다).',
     'Pod 의 상태 목록에는 컨테이너마다 재시작 횟수가 따로 있습니다. 이름과 횟수를 함께 뽑아 보세요(`-o jsonpath` 의 range 나 `describe`).',
     "for i in $(seq 1 60); do kubectl get pod duo -n $NS -o jsonpath='{range .status.containerStatuses[*]}{.restartCount}{\"\\n\"}{end}' | grep -qv '^0$' && break; sleep 2; done\nkubectl get pod duo -n $NS\nkubectl get pod duo -n $NS -o jsonpath='{range .status.containerStatuses[*]}{.name} {.restartCount}{\"\\n\"}{end}'\n# 예: c1 0 / c2 3\nkubectl get pod duo -n $NS -o jsonpath='{range .status.containerStatuses[*]}{.name} {.restartCount}{\"\\n\"}{end}' | awk '$2>0{print $1 > \"/tmp/crasher.txt\"; print $2 > \"/tmp/restarts.txt\"}'\ncat /tmp/crasher.txt /tmp/restarts.txt\n\n# get pods 의 RESTARTS 열은 Pod 안 컨테이너의 재시작 합계(가장 큰 값)만 보여 준다. 어느 컨테이너인지는 containerStatuses 나 describe 로 본다",
     CLEAN + DELP('duo') + "if [ $(( $(date +%s) % 2 )) -eq 0 ]; then A='sleep 3; exit 1'; B='sleep 3600'; else A='sleep 3600'; B='sleep 3; exit 1'; fi\n" + K + " apply -f - >/dev/null <<EOF\napiVersion: v1\nkind: Pod\nmetadata:\n  name: duo\nspec:\n  containers:\n  - name: c1\n    image: busybox\n    command: [\"sh\", \"-c\", \"$A\"]\n  - name: c2\n    image: busybox\n    command: [\"sh\", \"-c\", \"$B\"]\nEOF",
     [chk('컨테이너 이름을 저장했다', '[ -s /tmp/crasher.txt ]'),
      chk('재시작하는 컨테이너가 맞다', 'n=$(tr -d "[:space:]" < /tmp/crasher.txt); [ -n "$n" ] && [ "$(' + K + ' get pod duo -o jsonpath=\'{range .status.containerStatuses[*]}{.name} {.restartCount}{"\\n"}{end}\' | awk \'$2>0{print $1}\')" = "$n" ]'),
      chk('재시작 횟수가 실제를 넘지 않고 1 이상이다', 'n=$(tr -d "[:space:]" < /tmp/restarts.txt); c=$(' + K + ' get pod duo -o jsonpath=\'{range .status.containerStatuses[*]}{.name} {.restartCount}{"\\n"}{end}\' | awk \'$2>0{print $2}\'); case "$n" in ""|*[!0-9]*) exit 1;; esac; [ "$n" -ge 1 ] && [ "$n" -le "$c" ]')])
# 3
b.nt('Pod 는 그대로 두고 컨테이너만 재시작시키기',
     'Pod `keeper` 의 컨테이너는 종료 신호(SIGTERM)를 받으면 스스로 끝나도록 만들어져 있습니다. **Pod 를 지우거나 다시 만들지 말고**, 컨테이너 프로세스만 끝나게 해서 컨테이너가 **재시작**되게 하세요. Pod 가 Running 이 된 뒤에 하세요.\n\n채점은 같은 Pod(생성 때 받은 고유 ID 가 그대로)이면서 재시작 횟수가 1 이상인지 봅니다.',
     'Pod 를 지우면 재시작이 아니라 새 Pod 입니다. 컨테이너 안에서 명령을 실행할 수 있다면, 컨테이너 안에서 실행 중인 프로세스에 신호를 보내면 컨테이너가 끝납니다. 컨테이너의 메인 프로세스가 끝나면 어떻게 되는지 떠올려 보세요.',
     "kubectl wait --for=condition=Ready pod/keeper -n $NS --timeout=120s\nsleep 2   # 막 뜬 직후에는 프로그램이 신호 처리(trap)를 아직 걸지 않았을 수 있다\nkubectl exec keeper -n $NS -- kill 1\nsleep 5\nkubectl get pod keeper -n $NS\nkubectl get pod keeper -n $NS -o jsonpath='{.status.containerStatuses[0].lastState.terminated.exitCode}'\n\n# RESTARTS 가 1 이 되고 Pod 이름·IP·고유 ID 는 그대로다. 컨테이너만 새로 뜬다(컨테이너 안에 직접 쓴 파일은 사라진다). Pod 를 지우면 Deployment 같은 주인이 새 Pod 를 만드는 것이라 RESTARTS 는 0 으로 돌아간다",
     CLEAN + DELP('keeper') + K + " apply -f - >/dev/null <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: keeper\nspec:\n  containers:\n  - name: main\n    image: busybox\n    command: [\"sh\", \"-c\", \"trap 'exit 7' TERM; while true; do sleep 1; done\"]\nEOF\n" + K + " get pod keeper -o jsonpath='{.metadata.uid}' > /tmp/.keeper_uid",
     [chk('Pod 가 지워지지 않고 처음 그대로다', '[ -s /tmp/.keeper_uid ] && [ "$(' + K + ' get pod keeper -o jsonpath="{.metadata.uid}")" = "$(cat /tmp/.keeper_uid)" ]'),
      chk('컨테이너가 재시작됐다', 'c=$(' + RC('keeper') + '); case "$c" in ""|*[!0-9]*) exit 1;; esac; [ "$c" -ge 1 ]'),
      chk('다시 떠서 Running 이다', '[ "$(' + K + ' get pod keeper -o jsonpath="{.status.phase}")" = Running ]')])
# 4
b.nt('재시작해도 남는 폴더로 두 번째에 성공하기 (emptyDir)',
     'Pod `retry` 를 만들어 주세요(이미지 `busybox`, restartPolicy 는 기본값 그대로). 컨테이너는 **첫 실행에서는** `first` 를 출력하고 실패(종료 코드 1)하고, 컨테이너가 **재시작된 두 번째 실행에서는** `second` 를 출력한 뒤 `sleep 3600` 으로 계속 떠 있어야 합니다.\n\n첫 실행이었는지는 `/data/seen` 파일이 있는지로 구분합니다. 이 파일이 재시작 뒤에도 남도록 `/data` 에 알맞은 볼륨을 마운트하세요. 두 번째 실행이 Ready 가 될 때까지 기다린 뒤 끝내세요(10~20초).',
     '컨테이너의 쓰기 가능한 층은 재시작하면 새로 시작하지만, Pod 에 붙은 임시 볼륨은 Pod 가 사는 동안 유지됩니다. 파일이 있는지에 따라 갈라지는 명령은 `sh -c` 안에 `if` 로 쓸 수 있습니다.',
     "cat > /tmp/retry.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: retry\nspec:\n  containers:\n  - name: main\n    image: busybox\n    command:\n    - sh\n    - -c\n    - |\n      if [ -f /data/seen ]; then\n        echo second; sleep 3600\n      else\n        touch /data/seen; echo first; exit 1\n      fi\n    volumeMounts:\n    - name: data\n      mountPath: /data\n  volumes:\n  - name: data\n    emptyDir: {}\nEOF\nkubectl apply -n $NS -f /tmp/retry.yaml\nkubectl wait --for=condition=Ready pod/retry -n $NS --timeout=120s\nkubectl logs retry -n $NS --previous\nkubectl logs retry -n $NS\nkubectl get pod retry -n $NS\n\n# emptyDir 은 Pod 가 사는 동안 유지되어 컨테이너가 재시작해도 파일이 남는다. 컨테이너 안에 직접 만든 /seen 이었다면 매번 첫 실행이 되어 계속 실패한다. Pod 를 지우면 emptyDir 도 사라진다",
     CLEAN + DELP('retry'),
     [chk('Pod 가 정상으로 떠 있다', '[ "$(' + K + ' get pod retry -o jsonpath="{.status.phase} {.status.containerStatuses[0].ready}")" = "Running true" ]'),
      chk('재시작이 일어났다', 'c=$(' + RC('retry') + '); case "$c" in ""|*[!0-9]*) exit 1;; esac; [ "$c" -ge 1 ]'),
      chk('폴더가 Pod 볼륨(emptyDir)이고 /data 에 마운트됐다', '[ -n "$(' + K + ' get pod retry -o jsonpath="{.spec.volumes[*].emptyDir}")" ] && [ "$(' + K + ' get pod retry -o jsonpath="{.spec.containers[0].volumeMounts[*].mountPath}" | tr " " "\\n" | grep -cx /data)" = 1 ]'),
      chk('첫 실행과 두 번째 실행의 로그가 각각 남았다', K + ' logs retry --previous | grep -qx first && ' + K + ' logs retry | grep -qx second')])
# 5
b.nt('실패 이유를 로그에서 가져오기 (terminationMessagePolicy)',
     'Pod `crashy` 를 만들어 주세요. 이미지 `busybox`, restartPolicy `Never`, 명령은 `sh -c` 로 `echo starting; echo "disk full"; exit 1` 입니다(로그에 두 줄이 남고 실패).\n\n컨테이너가 끝난 뒤 **`kubectl get pod` 의 종료 상태(`terminated`)의 `message` 에 마지막 로그(`disk full`)가 자동으로 들어가도록** 하세요. 명령 안에서 종료 메시지 파일에 직접 쓰면 안 됩니다. Pod 가 실패로 끝날 때까지 기다린 뒤 끝내세요.',
     '컨테이너의 종료 메시지는 기본으로 지정한 파일에서만 읽습니다. 파일이 비어 있고 실패했을 때 로그의 끝부분을 대신 쓰게 하는 정책 필드가 컨테이너에 있습니다(`kubectl explain` 으로 찾으세요).',
     "cat > /tmp/crashy.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: crashy\nspec:\n  restartPolicy: Never\n  containers:\n  - name: main\n    image: busybox\n    command: [\"sh\", \"-c\", \"echo starting; echo 'disk full'; exit 1\"]\n    terminationMessagePolicy: FallbackToLogsOnError\nEOF\nkubectl apply -n $NS -f /tmp/crashy.yaml\nkubectl wait --for=jsonpath='{.status.phase}'=Failed pod/crashy -n $NS --timeout=120s\nkubectl get pod crashy -n $NS -o jsonpath='{.status.containerStatuses[0].state.terminated.message}'\n\n# 정책이 File(기본)이면 message 가 비어 있다. FallbackToLogsOnError 는 파일이 비었고 컨테이너가 실패했을 때만 로그 끝(최대 80줄·2KiB)을 메시지로 쓴다. 성공해서 끝나면 쓰지 않는다",
     CLEAN + DELP('crashy'),
     [chk('Pod 가 실패로 끝났다', '[ "$(' + K + ' get pod crashy -o jsonpath="{.status.phase}")" = Failed ]'),
      chk('명령이 요구한 그대로다(종료 메시지 파일을 직접 쓰지 않았다)', 'c=$(' + K + ' get pod crashy -o jsonpath="{.spec.containers[0].command} {.spec.containers[0].args}"); echo "$c" | grep -q "disk full" && echo "$c" | grep -q "exit 1" && ! echo "$c" | grep -q termination'),
      chk('종료 메시지 파일 경로는 기본값이다', '[ "$(' + K + ' get pod crashy -o jsonpath="{.spec.containers[0].terminationMessagePath}")" = /dev/termination-log ]'),
      chk('종료 메시지 정책을 설정했다', '[ "$(' + K + ' get pod crashy -o jsonpath="{.spec.containers[0].terminationMessagePolicy}")" = FallbackToLogsOnError ]'),
      chk('종료 상태의 메시지에 마지막 로그가 들어 있다', K + ' get pod crashy -o jsonpath="{.status.containerStatuses[0].state.terminated.message}" | grep -q "disk full"')])
# 6
b.nt('앱이 뜨기도 전에 죽이는 성급한 liveness 고치기',
     'Deployment `slowapp` 의 앱은 **시작하고 약 20초 뒤에** `/tmp/ready` 파일을 만들고, liveness 프로브는 이 파일이 있는지 봅니다. 그런데 프로브가 너무 성급해서(시작 1초 뒤부터 2초 간격, 1번 실패로 죽임) 앱이 준비되기 전에 컨테이너를 계속 죽입니다.\n\n**프로브를 없애거나 앱 명령·프로브 검사 내용을 바꾸지 말고** 시간 설정만 고쳐서, 20초짜리 기동을 견디되 앱이 진짜 멈췄을 때는 2분 안에 알아채게 하세요. 고친 뒤 새 Pod 가 뜨도록 반영하고, 새 Pod 가 Ready 가 될 때까지 기다린 뒤 끝내세요(방법은 자유).',
     '프로브가 처음 실패하기까지의 여유는 첫 검사 전 대기, 검사 간격, 연속 실패 허용 횟수로 정해집니다. 기동이 느린 앱만을 위한 프로브 종류도 따로 있습니다. 둘 중 어느 쪽이든 됩니다.',
     "kubectl get deploy slowapp -n $NS -o yaml > /tmp/slowapp.yaml\n# livenessProbe 의 시간 설정을 넉넉히 고친다\nkubectl patch deploy slowapp -n $NS --type json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/livenessProbe/initialDelaySeconds\",\"value\":30},{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/livenessProbe/periodSeconds\",\"value\":10},{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/livenessProbe/failureThreshold\",\"value\":3}]'\nkubectl rollout status deploy/slowapp -n $NS --timeout=120s\nkubectl get pods -n $NS -l app=slowapp\n\n# 첫 검사 전 30초 + 10초 간격 x 3번 = 60초 안에 /tmp/ready 가 생기면 살아남는다. startupProbe(기동 전용 프로브)로 같은 여유를 주는 방법도 맞다: 통과하기 전에는 liveness 가 시작되지 않는다. 너무 길게 잡으면 진짜 멈춘 앱을 늦게 알아챈다",
     CLEAN + K + " delete deployment slowapp --ignore-not-found --wait=false >/dev/null 2>&1\n" + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: slowapp\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: slowapp\n  template:\n    metadata:\n      labels:\n        app: slowapp\n    spec:\n      containers:\n      - name: main\n        image: busybox\n        command: [\"sh\", \"-c\", \"sleep 20; touch /tmp/ready; sleep 3600\"]\n        livenessProbe:\n          exec:\n            command: [\"test\", \"-f\", \"/tmp/ready\"]\n          initialDelaySeconds: 1\n          periodSeconds: 2\n          failureThreshold: 1\nEOF",
     [chk('앱 명령은 그대로다', 'c=$(' + K + ' get deploy slowapp -o jsonpath="{.spec.template.spec.containers[0].command}"); echo "$c" | grep -q "sleep 20" && echo "$c" | grep -q "touch /tmp/ready"'),
      chk('liveness 프로브의 검사 명령은 그대로다', '[ "$(' + K + ' get deploy slowapp -o jsonpath="{.spec.template.spec.containers[0].livenessProbe.exec.command}")" = \'["test","-f","/tmp/ready"]\' ]'),
      chk('앱이 뜨기까지 기다려 주는 시간이 20초보다 충분히 길다', 'sp=$(' + K + ' get deploy slowapp -o jsonpath="{.spec.template.spec.containers[0].startupProbe.exec.command}"); '
          'if [ -n "$sp" ]; then [ "$sp" = \'["test","-f","/tmp/ready"]\' ] || exit 1; '
          'w=$(' + K + ' get deploy slowapp -o jsonpath="{.spec.template.spec.containers[0].startupProbe.initialDelaySeconds},{.spec.template.spec.containers[0].startupProbe.periodSeconds},{.spec.template.spec.containers[0].startupProbe.failureThreshold}" | awk -F, \'{print $1+$2*$3}\'); '
          'else w=$(' + K + ' get deploy slowapp -o jsonpath="{.spec.template.spec.containers[0].livenessProbe.initialDelaySeconds},{.spec.template.spec.containers[0].livenessProbe.periodSeconds},{.spec.template.spec.containers[0].livenessProbe.failureThreshold}" | awk -F, \'{print $1+$2*$3}\'); fi; [ "${w:-0}" -ge 30 ]'),
      chk('멈춘 앱을 알아채는 데 걸리는 시간이 2분을 넘지 않는다', 'for pr in livenessProbe startupProbe; do w=$(' + K + ' get deploy slowapp -o jsonpath="{.spec.template.spec.containers[0].$pr.initialDelaySeconds},{.spec.template.spec.containers[0].$pr.periodSeconds},{.spec.template.spec.containers[0].$pr.failureThreshold}" | awk -F, \'{print $1+$2*$3}\'); [ "${w:-0}" -le 120 ] || exit 1; done'),
      chk('지금 떠 있는 Pod 가 준비됐고 재시작이 없다', 'o=$(' + K + ' get pods -l app=slowapp -o jsonpath=\'{range .items[*]}{.metadata.deletionTimestamp}|{.status.containerStatuses[0].ready} {.status.containerStatuses[0].restartCount}{"\\n"}{end}\' | awk -F"|" \'$1==""{print $2}\'); [ -n "$o" ] && [ "$(echo "$o" | sort -u)" = "true 0" ]'),
      chk('고친 내용이 Deployment 에 반영됐다', '[ "$(' + K + ' get deploy slowapp -o jsonpath="{.metadata.generation}")" -gt 1 ] && [ "$(' + K + ' get deploy slowapp -o jsonpath="{.metadata.generation}")" = "$(' + K + ' get deploy slowapp -o jsonpath="{.status.observedGeneration}")" ]')])
# 7
b.nt('Deployment 의 Available 조건 읽기',
     'Deployment `api` 는 복제본이 2개인데 Pod 가 Ready 가 되지 못하고 있습니다. `conditions` 목록에서 **종류가 `Available` 인 조건**의 `status` 와 `reason` 을 읽어, **공백 하나로 이어서 한 줄**로 `/tmp/cond.txt` 에 저장하세요. (예: `True SomeReason` 형태)',
     'Deployment 의 상태 안에 조건 목록이 있고, 각 조건에 type·status·reason 이 있습니다. jsonpath 의 필터로 type 이 Available 인 항목만 고를 수 있습니다.',
     "kubectl get deploy api -n $NS -o jsonpath='{.status.conditions[*].type}'; echo\nkubectl get deploy api -n $NS -o jsonpath='{.status.conditions[?(@.type==\"Available\")].status} {.status.conditions[?(@.type==\"Available\")].reason}' > /tmp/cond.txt\ncat /tmp/cond.txt\n\n# False MinimumReplicasUnavailable. Available 은 maxUnavailable 을 지킬 만큼 Pod 가 준비됐는지를 나타낸다(준비된 Pod 가 모자라면 False). Progressing 은 롤아웃이 진행·완료되는지(ProgressDeadlineExceeded 면 막힘)를 나타내 서로 다르다",
     CLEAN + K + " delete deployment api --ignore-not-found --wait=false >/dev/null 2>&1\n" + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: api\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: api\n  template:\n    metadata:\n      labels:\n        app: api\n    spec:\n      containers:\n      - name: web\n        image: nginx\n        readinessProbe:\n          httpGet:\n            path: /no-such-path\n            port: 80\nEOF",
     [chk('파일이 있다', '[ -s /tmp/cond.txt ]'),
      chk('Available 조건의 status 와 reason 이 한 줄로 맞다', 'v=$(' + K + " get deploy api -o jsonpath='{.status.conditions[?(@.type==\"Available\")].status} {.status.conditions[?(@.type==\"Available\")].reason}'); [ -n \"$v\" ] && [ \"$(tr -s '[:space:]' ' ' < /tmp/cond.txt | sed 's/ $//')\" = \"$v\" ] && [ \"$(grep -c . /tmp/cond.txt)\" = 1 ]")])
# 8
b.choice('컨테이너가 재시작되면 사라지는 것', 'Pod 안의 컨테이너 하나가 죽어서 **같은 Pod 안에서 재시작**됐습니다. 재시작 뒤에 **더는 남아 있지 않은 것**은?', '3·4번 실습에서 무엇이 그대로이고 무엇이 새로 시작했는지 떠올려 보세요.',
         ["컨테이너 안에서 이미지 위에 직접 만들어 둔 파일", "같은 Pod 의 emptyDir 볼륨에 컨테이너가 써 둔 파일", "Pod 에 배정된 IP 주소와 Pod 고유 ID(UID)", "Pod 상태(status)에 기록된 이 컨테이너의 재시작 횟수(restartCount) 값"], 0,
         '컨테이너가 재시작되면 이미지에서 새로 시작하므로 컨테이너의 쓰기 가능한 층에 직접 쓴 파일은 사라집니다. Pod 는 그대로여서 IP·고유 ID·emptyDir 파일은 남고, 재시작 횟수는 오히려 늘어납니다. Pod 를 지우면 emptyDir 도 함께 사라집니다.')
# 9
b.fill('직전 종료 이유 한 칸 읽기', '컨테이너가 재시작되어 지금은 Running 인 Pod `web` 에서, **직전에 죽은 이유**(예: `OOMKilled`, `Error`)만 표로 보려고 합니다. 빈칸에 알맞은 경로를 고르세요.', '지금 상태(state)는 Running 이라 종료 정보가 없습니다. 지난 상태를 담는 필드를 떠올려 보세요.',
       'kubectl get pod web -o custom-columns=이유:.status.containerStatuses[0].{0}', ['state.terminated.reason', 'lastState.reason', 'lastState.terminated.reason', 'state.waiting.reason', 'lastState.exitCode'], [2],
       '재시작된 컨테이너의 `state` 는 Running 이고, 직전 종료 정보는 `lastState.terminated` 아래(reason, exitCode, message 등)에 있습니다. `state.terminated` 는 지금 종료된 상태일 때만 채워지고, `lastState.reason` 이라는 필드는 없으며, `lastState.exitCode` 라는 필드는 없고(종료 코드는 `lastState.terminated.exitCode`), `state.waiting.reason` 은 CrashLoopBackOff 처럼 대기 중일 때의 이유입니다.')
# 10
b.order('계속 재시작하는 Pod 원인 찾는 순서', '`describe` 로 보니 종료 이유가 `Error`(종료 코드 1)로만 나와 **앱이 남긴 마지막 로그를 더 봐야 하는** 상황입니다. 문제 Pod 를 처음 알아채는 것부터 고친 뒤 확인하는 것까지, 일어나야 하는 순서로 놓으세요.', '쉽게 얻는 정보부터 깊은 정보 순으로 모으고, 손대는 일은 마지막에 합니다.',
         ['kubectl logs --previous 로 직전 컨테이너가 남긴 마지막 로그를 읽는다', '원인에 맞게 설정을 고쳐 다시 반영하고 새 Pod 가 안정적인지 본다', 'kubectl get pods 에서 RESTARTS 가 늘고 CrashLoopBackOff 인 것을 확인한다', 'kubectl describe 로 Last State 의 이유와 종료 코드를 읽는다'], [2, 3, 0, 1],
         '먼저 어떤 Pod 가 문제인지 RESTARTS 와 상태로 확인하고, describe 에서 직전 종료의 이유와 코드를 읽습니다. 이유만으로 부족하면 `--previous` 로 죽기 직전 컨테이너의 로그에서 단서를 찾습니다(지금 컨테이너의 로그는 막 시작한 것이라 비어 있기 쉽습니다). 원인을 알았으면 고쳐 반영하고, 새 Pod 의 RESTARTS 가 더 늘지 않는지 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# RESTARTS 가 1 이상이 될 때까지 지켜본다. 늘어나면 Ctrl+C 로 멈춘다
kubectl get pod duo -n $NS -w

# 컨테이너마다 이름과 재시작 횟수를 본다
kubectl describe pod duo -n $NS | grep -E '^  c[12]:|Restart Count'

echo c2 > /tmp/crasher.txt
echo 3 > /tmp/restarts.txt

# get pods 의 RESTARTS 열은 Pod 안 컨테이너의 재시작을 모두 더한 값이다. 어느 컨테이너인지는 describe 로 본다''',
})

if __name__ == '__main__':
    preview(b)
