import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 695: k8s 컨테이너 실행·Deployment 읽기 3 — exec 의 따옴표(어느 쪽 셸이 변수를 푸나), 종료 코드에서 신호 알아내기,
# 컨테이너가 둘인 Deployment 에서 한쪽 이미지만 한 번에 바꾸기, Pod 가 하나도 없는 Deployment 의 이유는 ReplicaSet 이벤트에,
# kubectl run 의 옵션(--labels·--env·--port·--command), 정상 종료하는 작업을 Deployment 로 띄운 실수를 Job 으로 옮기기, kubectl attach 로 표준 입력 보내기.
# 단원 64(컨테이너 실행·재시작·Deployment 읽기)의 퀴즈 주제를 손으로 해 보는 세트. 이미지 받기는 기다리지 않는다.
# 앞 세트: 654(fieldRef·재시작 횟수·컨테이너만 재시작·emptyDir·FallbackToLogsOnError·성급한 liveness·Available 조건),
#   672(ReplicaSet 만든 순서·exec 종료 코드 스크립트·재시작 순위·digest·네이티브 사이드카·selector 불일치·selector 바꾸기). 모두 다른 각도다.
# 겹침 확인: category=k8s 의 terminal 퀘스트 제목 전체(세트 6~683)와 sibling 세트 파일(set641~set694)의 과제 제목을 대조했다. 각 과제가 새로운 이유:
#   1 exec 따옴표: 375 는 exec -c, 484 는 cp, 497 은 exec -i 로 입력 흘려 넣기, 672 는 exec 종료 코드. 내 셸이 먼저 푸는 변수와 컨테이너 셸이 푸는 변수를 가르는 건 없음.
#   2 종료 코드에서 신호: 339·483·500 은 종료 코드를 읽기만, 670 은 SIGTERM 을 못 받아 늦게 끝나는 Pod. 128+N 으로 신호 이름을 풀어 내는 건 없음.
#   3 컨테이너 둘 Deployment: 230 은 컨테이너 하나의 set image, 375 는 Pod 의 컨테이너 둘. 이름으로 한쪽만 바꾸고 리비전 하나만 만드는 건 없음.
#   4 Pod 없는 Deployment: 23 은 replicas 0, 351 은 limits 를 넘어 거부, 632 는 PSA 거부, 683 은 priorityClassName. 없는 서비스 어카운트와 ReplicaSet 이벤트 읽기는 없음.
#   5 kubectl run 옵션: 6·20 은 기본 run, 500 은 run --rm -i, 19 는 dry-run 뼈대, 496 은 create deployment -- 명령. --labels·--env·--port·--command 는 없음.
#   6 Deployment 로 띄운 한 번짜리 작업: 220·313 은 정책 퀴즈, 233·22 는 Job 만들기. Deployment 가 정상 종료도 되살리는 모습(Completed, 종료 코드 0)을 읽고 Job 으로 옮기는 건 없음.
#   7 kubectl attach: 497 은 exec -i. 실행 중인 컨테이너의 표준 입력에 붙는 attach 는 없음.

K = 'kubectl -n "$NS"'
# 같은 세션 네임스페이스에서 과제를 이어 풀기 때문에 앞 과제의 워크로드를 치워 쿼터(pods)를 비운다.
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/.s695_*; "
         + K + " delete deployment storefront payroll once --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete job once --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete pod envbox sigpod runme echoer --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete serviceaccount payroll-runner --ignore-not-found >/dev/null 2>&1\n")
P = lambda n, path: K + f" get pod {n} -o jsonpath='{path}'"
D = lambda n, path: K + f" get deployment {n} -o jsonpath='{path}'"

b = SetBuilder(695, 'k8s 컨테이너 실행·Deployment 읽기 3: exec 따옴표, 종료 코드의 신호, 컨테이너 둘 Deployment 한쪽만 바꾸기, Pod 없는 Deployment 의 이벤트, run 옵션, 한 번짜리 작업, attach',
               '컨테이너 안의 셸이 변수를 풀게 하는 exec 따옴표, 종료 코드 128+N 에서 죽인 신호 알아내기, 컨테이너가 둘인 Deployment 에서 한쪽 이미지만 한 번의 롤아웃으로 바꾸기, Pod 가 하나도 없는 Deployment 의 이유를 ReplicaSet 이벤트에서 찾기, kubectl run 의 옵션으로 한 줄에 Pod 만들기, 정상 종료하는 작업을 Deployment 로 띄웠을 때 생기는 일을 읽고 Job 으로 옮기기, kubectl attach 로 실행 중인 컨테이너의 표준 입력에 글자 보내기를 직접 해 봅니다.',
               'k8s', 'k8s', 64, 40, '🔬',
               [{"title": "kubectl exec", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_exec/"}, {"title": "Deployment", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"}, {"title": "Pod 수명 주기", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/"}, {"title": "kubectl run", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_run/"}, {"title": "Job", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"}], 695)

# 1
b.nt('컨테이너 안의 셸이 변수를 풀게 하기',
     'Pod `envbox` 가 떠 있습니다(Running 이 될 때까지 기다리세요). 컨테이너에는 환경 변수 `STAGE` 가 있고, 시작할 때 만든 파일 `/tmp/boot` 도 있습니다. **컨테이너 안에서** 아래 세 값을 `/` 로 이어 한 줄로 만들어 내 터미널의 `/tmp/id.txt` 에 저장하세요.\n\n`STAGE 환경 변수` / `HOSTNAME 환경 변수` / `/tmp/boot 파일의 내용`\n\n(예: `x/y/z` 모양) 내 터미널에는 `STAGE` 가 없고 `HOSTNAME` 은 내 터미널 컨테이너의 것이라, 변수를 내 셸이 먼저 풀어 버리면 값이 틀립니다.',
     '`kubectl exec` 는 `--` 뒤의 명령을 그대로 컨테이너에서 실행할 뿐 셸이 아닙니다. 변수와 명령 치환을 컨테이너 쪽에서 풀리게 하려면, 컨테이너에서 셸을 실행하게 하고 내 셸이 건드리지 못하도록 따옴표를 골라야 합니다.',
     "kubectl wait --for=condition=Ready pod/envbox -n $NS --timeout=120s\nkubectl exec envbox -n $NS -- sh -c 'echo \"$STAGE/$HOSTNAME/$(cat /tmp/boot)\"' > /tmp/id.txt\ncat /tmp/id.txt\n\n# 작은따옴표로 감싸면 내 셸은 $ 를 건드리지 않고 그대로 넘기고, 컨테이너의 sh -c 가 변수를 푼다. 큰따옴표나 따옴표 없이 쓰면 내 터미널의 STAGE(없음)와 내 HOSTNAME 으로 풀려 버린다",
     CLEAN + "case $(( $(date +%s) % 3 )) in 0) S=canary;; 1) S=stable;; *) S=beta;; esac\n"
     + "sed \"s/@S@/$S/\" <<'EOF' | " + K + " apply -f - >/dev/null\napiVersion: v1\nkind: Pod\nmetadata:\n  name: envbox\nspec:\n  containers:\n  - name: main\n    image: busybox:1.36\n    env:\n    - name: STAGE\n      value: @S@\n    command:\n    - sh\n    - -c\n    - |\n      cat /proc/sys/kernel/random/uuid > /tmp/boot\n      sleep 3600\nEOF\n",
     [chk('Pod 가 Running 이다', '[ "$(' + P('envbox', '{.status.phase}') + ')" = Running ]'),
      chk('파일에 한 줄이 저장돼 있다', '[ -s /tmp/id.txt ] && [ "$(grep -c "" /tmp/id.txt)" = 1 ]'),
      chk('첫 칸이 컨테이너의 환경 변수 값이다', 'v=$(' + K + " exec envbox -- sh -c 'echo \"$STAGE\"') && [ -n \"$v\" ] && [ \"$(cut -d/ -f1 /tmp/id.txt)\" = \"$v\" ]"),
      chk('둘째 칸이 컨테이너가 보는 호스트 이름이다', 'v=$(' + K + " exec envbox -- sh -c 'echo \"$HOSTNAME\"') && [ -n \"$v\" ] && [ \"$(cut -d/ -f2 /tmp/id.txt)\" = \"$v\" ]"),
      chk('셋째 칸이 컨테이너 안 파일의 내용이다', 'v=$(' + K + ' exec envbox -- cat /tmp/boot) && [ -n "$v" ] && [ "$(cut -d/ -f3- /tmp/id.txt)" = "$v" ]')])
# 2
b.nt('종료 코드에서 죽인 신호 알아내기',
     'Pod `sigpod`(restartPolicy `Never`)의 컨테이너는 하위 프로세스에 **어떤 신호**를 보내 죽이고, 그 결과 컨테이너가 코드를 남기고 끝납니다. Pod 가 Failed 가 된 뒤에 아래 두 파일을 만드세요.\n\n- `/tmp/code.txt`: 컨테이너의 **종료 코드**(숫자만)\n- `/tmp/signal.txt`: 그 코드가 뜻하는 **신호 이름**(`TERM` 처럼 `SIG` 를 뗀 이름, 대문자)\n\n신호 번호와 이름의 대응은 `kill -l` 로 볼 수 있습니다.',
     '종료 코드는 컨테이너의 종료 상태(`terminated`)에 있습니다. 코드가 신호와 어떻게 이어지는지는 큰 숫자 코드를 보고 짐작해 보세요. 신호 번호와 이름의 대응표는 `kill -l` 로 볼 수 있습니다.',
     "kubectl wait --for=jsonpath='{.status.phase}'=Failed pod/sigpod -n $NS --timeout=120s\nC=$(kubectl get pod sigpod -n $NS -o jsonpath='{.status.containerStatuses[0].state.terminated.exitCode}')\necho \"$C\" > /tmp/code.txt\nkill -l $((C - 128)) > /tmp/signal.txt\ncat /tmp/code.txt /tmp/signal.txt\n\n# 프로세스가 신호를 받고 죽으면 종료 코드는 128 에 신호 번호를 더한 값이다. 137 = 128 + 9(KILL), 143 = 128 + 15(TERM). 종료 코드만 보고도 어떤 신호로 끝났는지 알 수 있다",
     CLEAN + "set -- 1 2 6 9 10 11 14 15; shift $(( $(date +%s) % 8 )); N=$1\n"
     + "sed \"s/@N@/$N/\" <<'EOF' | " + K + " apply -f - >/dev/null\napiVersion: v1\nkind: Pod\nmetadata:\n  name: sigpod\nspec:\n  restartPolicy: Never\n  containers:\n  - name: main\n    image: busybox:1.36\n    command:\n    - sh\n    - -c\n    - |\n      sleep 30 &\n      kill -@N@ $!\n      wait $!\n      exit $?\nEOF\n",
     [chk('Pod 가 Failed 로 끝났다', '[ "$(' + P('sigpod', '{.status.phase}') + ')" = Failed ]'),
      chk('종료 코드를 저장했다', 'c=$(' + P('sigpod', '{.status.containerStatuses[0].state.terminated.exitCode}') + '); [ -n "$c" ] && [ "$(tr -d "[:space:]" < /tmp/code.txt)" = "$c" ]'),
      chk('신호 이름이 맞다', 'c=$(' + P('sigpod', '{.status.containerStatuses[0].state.terminated.exitCode}') + '); n=$((c - 128)); case $n in 1) s=HUP;; 2) s=INT;; 6) s=ABRT;; 9) s=KILL;; 10) s=USR1;; 11) s=SEGV;; 14) s=ALRM;; 15) s=TERM;; *) exit 1;; esac; g=$(tr -d "[:space:]" < /tmp/signal.txt | sed "s/^SIG//"); [ "$g" = "$s" ]')])
# 3
b.nt('컨테이너가 둘인 Deployment 에서 한쪽만 바꾸기',
     'Deployment `storefront` 의 Pod 에는 컨테이너가 둘입니다: `web`(`nginx:1.26`)과 `agent`(`busybox:1.36`). **`web` 의 이미지만 `nginx:1.27`** 로 바꾸세요. `agent` 는 그대로 두고, Deployment 를 지우거나 다시 만들지 마세요.\n\n롤아웃은 **한 번**만 일어나야 합니다(바꾼 뒤의 리비전 번호가 2). 새 Pod 가 모두 준비될 때까지 기다린 뒤 끝내세요.',
     '이미지를 바꾸는 명령은 `컨테이너이름=이미지` 모양으로 바꿀 대상을 이름으로 가리킵니다. 대상을 잘못 쓰면 오류가 나거나 모든 컨테이너가 바뀝니다. 명령을 두 번 나눠 실행하면 롤아웃도 두 번 일어납니다.',
     "kubectl set image deployment/storefront web=nginx:1.27 -n $NS\nkubectl rollout status deployment/storefront -n $NS --timeout=120s\nkubectl get deployment storefront -n $NS -o wide\n\n# 컨테이너이름=이미지 로 한쪽만 바꾼다. *=nginx:1.27 처럼 모두 바꾸는 쓰기는 agent 까지 바꿔 버린다. Pod 템플릿이 바뀌면 새 ReplicaSet 이 생겨 리비전이 하나 오른다",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: storefront\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: storefront\n  template:\n    metadata:\n      labels:\n        app: storefront\n    spec:\n      containers:\n      - name: web\n        image: nginx:1.26\n      - name: agent\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\nEOF\n"
     + K + " get deployment storefront -o jsonpath='{.metadata.uid}' > /tmp/.s695_uid\n",
     [chk('web 컨테이너의 이미지가 요구한 버전이다', '[ "$(' + D('storefront', '{.spec.template.spec.containers[?(@.name=="web")].image}') + ')" = nginx:1.27 ]'),
      chk('agent 컨테이너는 그대로다', '[ "$(' + D('storefront', '{.spec.template.spec.containers[?(@.name=="agent")].image}') + ')" = busybox:1.36 ] && ' + D('storefront', '{.spec.template.spec.containers[?(@.name=="agent")].command}') + ' | grep -q sleep && [ "$(' + D('storefront', '{.spec.template.spec.containers[*].name}') + ')" = "web agent" ]'),
      chk('지우고 다시 만든 것이 아니라 처음의 Deployment 다', 'u=$(' + D('storefront', '{.metadata.uid}') + '); [ -n "$u" ] && [ -s /tmp/.s695_uid ] && [ "$u" = "$(cat /tmp/.s695_uid)" ]'),
      chk('롤아웃이 한 번만 일어났다', '[ "$(' + D('storefront', '{.metadata.annotations.deployment\\.kubernetes\\.io/revision}') + ')" = 2 ]'),
      chk('새 Pod 가 모두 준비됐다', 'a=$(' + D('storefront', '{.spec.replicas} {.status.updatedReplicas} {.status.readyReplicas} {.status.replicas}') + '); [ "$a" = "1 1 1 1" ]')])
# 4
b.nt('Pod 가 하나도 없는 Deployment: 이유는 어디에 적힐까',
     'Deployment `payroll`(복제본 2)을 만들었는데 **Pod 가 하나도 생기지 않습니다**. Pod 가 없으니 Pod 의 이벤트는 비어 있습니다. 이유를 찾아서 두 가지를 하세요.\n\n1. 이유가 적힌 이벤트의 **reason** 과 그 이벤트가 붙은 **오브젝트 종류**를 공백 하나로 이어 한 줄로 `/tmp/why.txt` 에 저장 (예: `SomeReason SomeKind` 모양)\n2. 원인을 고쳐 Pod 2개가 모두 준비되게 하기 (Deployment 를 지우고 다시 만들지는 마세요)',
     'Deployment 는 직접 Pod 를 만들지 않고 아래 단계의 오브젝트에 맡깁니다. Pod 를 만들려다 실패한 기록은 그 오브젝트에 이벤트로 남습니다. 이벤트 목록(`kubectl get events`)에서 종류 열을 보거나, 그 오브젝트를 `describe` 해 보세요.',
     "kubectl get deployment payroll -n $NS\nkubectl get rs -n $NS -l app=payroll\nkubectl get events -n $NS --field-selector reason=FailedCreate\necho 'FailedCreate ReplicaSet' > /tmp/why.txt\n# 이벤트 메시지: serviceaccount \"payroll-runner\" not found\nkubectl create serviceaccount payroll-runner -n $NS\nkubectl rollout status deployment/payroll -n $NS --timeout=120s\n\n# Pod 가 없으면 Pod 이벤트도 없다. ReplicaSet 이 Pod 를 만들다 실패한 이유(FailedCreate)가 ReplicaSet 의 이벤트에 남는다. 서비스 어카운트를 만들어 주면 ReplicaSet 이 다시 시도해 Pod 가 생긴다(재시도 간격이 늘어나 있으면 잠시 걸릴 수 있다)",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: payroll\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: payroll\n  template:\n    metadata:\n      labels:\n        app: payroll\n    spec:\n      serviceAccountName: payroll-runner\n      containers:\n      - name: main\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\nEOF\n"
     + K + " get deployment payroll -o jsonpath='{.metadata.uid}' > /tmp/.s695_uid\n",
     [chk('이유 파일이 있다', '[ -s /tmp/why.txt ] && [ "$(grep -c "" /tmp/why.txt)" = 1 ]'),
      chk('실제 이벤트의 reason 과 오브젝트 종류가 맞다', 'g=$(tr -s "[:space:]" " " < /tmp/why.txt | sed "s/ $//"); r=${g% *}; k=${g#* }; [ "$r" != "$g" ] && [ -n "$(' + K + ' get events --field-selector "reason=$r,involvedObject.kind=$k" -o name 2>/dev/null)" ] && [ "$r" = FailedCreate ]'),
      chk('처음의 Deployment 이고 복제본은 그대로다', 'u=$(' + D('payroll', '{.metadata.uid}') + '); [ -n "$u" ] && [ -s /tmp/.s695_uid ] && [ "$u" = "$(cat /tmp/.s695_uid)" ] && [ "$(' + D('payroll', '{.spec.replicas}') + ')" = 2 ]'),
      chk('Pod 가 쓰는 서비스 어카운트가 실제로 있다', 's=$(' + D('payroll', '{.spec.template.spec.serviceAccountName}') + '); ' + K + ' get serviceaccount "${s:-default}" >/dev/null 2>&1'),
      chk('Pod 2개가 모두 준비됐다', '[ "$(' + D('payroll', '{.status.readyReplicas}') + ')" = 2 ]')])
# 5
b.nt('kubectl run 한 줄로 설정까지 담아 Pod 만들기',
     '**`kubectl run` 으로** Pod `runme` 를 만들어 주세요(YAML 파일을 따로 쓰지 말고 한 줄로). 조건은 아래와 같습니다.\n\n- 이미지 `busybox:1.36`, 재시작 정책 `Never`\n- 라벨 `tier=lab`, 환경 변수 `MODE=fast`, 컨테이너 포트 `8080` 선언\n- 컨테이너가 실행할 **명령(command)** 이 `sleep 3600` (이미지의 기본 명령을 대체하는 `command` 이고, `args` 가 아닙니다)\n\nPod 가 Running 이 될 때까지 기다린 뒤 끝내세요.',
     '`kubectl run --help` 의 옵션 목록에서 라벨·환경 변수·포트·재시작 정책을 찾으세요. 이름 뒤 `--` 다음에 쓴 말은 기본으로 컨테이너의 인자(args)가 됩니다. 이것을 명령(command)으로 넣게 하는 스위치가 따로 있습니다.',
     "kubectl run runme -n $NS --image=busybox:1.36 --restart=Never --labels=tier=lab --env=MODE=fast --port=8080 --command -- sleep 3600\nkubectl wait --for=condition=Ready pod/runme -n $NS --timeout=120s\nkubectl get pod runme -n $NS -o jsonpath='{.spec.containers[0].command} {.spec.containers[0].args}'\n\n# --command 가 없으면 sleep 3600 은 args 로 들어가고 command 는 비어 있다(busybox 에는 기본 ENTRYPOINT 가 없어 args 만으로도 돌긴 하지만, 스펙의 command 는 비어 있다. ENTRYPOINT 가 있는 이미지에서는 args 가 그 뒤에 붙는 인자가 된다)",
     CLEAN,
     [chk('kubectl run 으로 만든 Pod 다', K + " get pod runme -o jsonpath='{.metadata.managedFields[*].manager}' | tr ' ' '\\n' | grep -qx kubectl-run"),
      chk('이미지와 재시작 정책이 맞다', '[ "$(' + P('runme', '{.spec.containers[0].image} {.spec.restartPolicy}') + ')" = "busybox:1.36 Never" ]'),
      chk('라벨·환경 변수·포트가 맞다', '[ "$(' + P('runme', '{.metadata.labels.tier}') + ')" = lab ] && [ "$(' + P('runme', '{.spec.containers[0].env[?(@.name=="MODE")].value}') + ')" = fast ] && [ "$(' + P('runme', '{.spec.containers[0].ports[0].containerPort}') + ')" = 8080 ]'),
      chk('실행할 말이 command 에 들어 있고 args 는 비어 있다', '[ "$(' + P('runme', '{.spec.containers[0].command}') + ')" = \'["sleep","3600"]\' ] && [ -z "$(' + P('runme', '{.spec.containers[0].args}') + ')" ]'),
      chk('Pod 가 Running 이다', '[ "$(' + P('runme', '{.status.phase}') + ')" = Running ]')])
# 6
b.nt('끝나는 작업을 Deployment 로 띄웠을 때',
     'Deployment `once` 는 한 줄을 출력하고 **정상 종료(종료 코드 0)** 하는 작업을 돌립니다. 그런데 Pod 가 끝없이 다시 뜹니다. 아래 순서로 정리하세요.\n\n1. Pod 가 한 번 이상 재시작할 때까지 기다린 뒤, 컨테이너의 **직전 종료 상태**에서 `reason` 과 종료 코드를 공백 하나로 이어 한 줄로 `/tmp/why.txt` 에 저장 (예: `Something 3` 모양)\n2. Deployment 와 **같은 명령**을 한 번만 실행하는 **Job** 을 만들어 끝까지(Complete) 돌리기\n3. Deployment `once` 를 지우기\n\nJob 이 끝난 뒤에 Deployment 를 지우세요. 명령은 Deployment 에 적힌 것을 읽어서 쓰세요.',
     '재시작한 컨테이너의 `state` 는 지금 상태이고, 직전 종료 정보는 `lastState` 아래에 있습니다. 이 작업은 실패한 게 아니라는 점이 이유 값에 드러납니다. Job 은 `kubectl create job` 으로 만들 수 있고, 명령은 이름 뒤 `--` 로 줍니다.',
     "for i in $(seq 1 60); do [ \"$(kubectl get pods -n $NS -l app=once -o jsonpath='{.items[0].status.containerStatuses[0].restartCount}')\" -ge 1 ] 2>/dev/null && break; sleep 2; done\nkubectl get pods -n $NS -l app=once -o jsonpath='{.items[0].status.containerStatuses[0].lastState.terminated.reason} {.items[0].status.containerStatuses[0].lastState.terminated.exitCode}' > /tmp/why.txt\ncat /tmp/why.txt\nCMD=$(kubectl get deployment once -n $NS -o jsonpath='{.spec.template.spec.containers[0].command[2]}')\nkubectl create job once -n $NS --image=busybox:1.36 -- sh -c \"$CMD\"\nkubectl wait --for=condition=complete job/once -n $NS --timeout=120s\nkubectl delete deployment once -n $NS\n\n# Deployment 의 Pod 는 restartPolicy 가 Always 라서 성공해서 끝나도 다시 시작한다(reason Completed, 종료 코드 0). 한 번만 실행하고 끝나는 작업은 Job 이 맞다",
     CLEAN + "T=$(date +%s | tail -c 7); echo \"$T\" > /tmp/.s695_tok\n"
     + "sed \"s/@T@/$T/\" <<'EOF' | " + K + " apply -f - >/dev/null\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: once\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: once\n  template:\n    metadata:\n      labels:\n        app: once\n    spec:\n      containers:\n      - name: main\n        image: busybox:1.36\n        command: [\"sh\", \"-c\", \"echo batch-@T@ finished; exit 0\"]\nEOF\n",
     [chk('이유 파일이 한 줄로 있다', '[ -s /tmp/why.txt ] && [ "$(grep -c "" /tmp/why.txt)" = 1 ]'),
      chk('직전 종료의 reason 과 종료 코드가 맞다', '[ "$(tr -s "[:space:]" " " < /tmp/why.txt | sed "s/ $//")" = "Completed 0" ]'),
      chk('Deployment 와 같은 명령을 실행하는 Job 이 끝까지 돌았다', 't=$(cat /tmp/.s695_tok); ' + K + " get jobs -o jsonpath='{range .items[*]}{.status.succeeded} {.spec.template.spec.containers[0].command} {.spec.template.spec.containers[0].args}{\"\\n\"}{end}' | tr -d '[]\"' | tr ',' ' ' | grep -q \"^1 .*batch-$t finished\""),
      chk('Deployment 는 지워졌다', '! ' + K + ' get deployment once >/dev/null 2>&1')])
# 7
b.nt('실행 중인 컨테이너의 표준 입력에 붙기',
     'Pod `echoer`(표준 입력을 열어 둔 상태)의 컨테이너는 입력으로 한 줄을 받을 때마다 `GOT:` 뒤에 그 줄을 붙여 로그로 출력합니다. Running 이 될 때까지 기다린 뒤, **파일 `/tmp/token.txt` 의 내용**을 이 컨테이너의 표준 입력으로 보내세요. 새 컨테이너를 실행하거나 컨테이너 안에서 직접 쓰지 말고, **이미 실행 중인 프로세스의 입력**으로 보내야 합니다.\n\n`kubectl logs echoer` 에 `GOT:` 로 시작하는 줄이 나오면 끝입니다. 토큰 파일은 고치지 마세요.',
     '실행 중인 컨테이너의 표준 입력·출력에 붙는 kubectl 하위 명령이 따로 있습니다(`exec` 와 달리 새 프로세스를 만들지 않습니다). 입력을 보내려면 표준 입력을 연결하는 옵션이 필요하고, 입력은 파이프나 리다이렉션으로 줄 수 있습니다.',
     "kubectl wait --for=condition=Ready pod/echoer -n $NS --timeout=120s\nkubectl attach echoer -n $NS -i < /tmp/token.txt\nsleep 1\nkubectl logs echoer -n $NS | tail -3\n\n# attach 는 PID 1 의 표준 입력·출력에 붙는다(exec 는 새 프로세스를 만든다). Pod 의 stdin: true 가 있어야 입력을 받을 수 있다",
     CLEAN + "echo \"tok-$(date +%s)\" > /tmp/token.txt; cp /tmp/token.txt /tmp/.s695_tok\n"
     + K + " apply -f - >/dev/null <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: echoer\nspec:\n  containers:\n  - name: main\n    image: busybox:1.36\n    stdin: true\n    command:\n    - sh\n    - -c\n    - |\n      while true; do\n        if read l; then echo \"GOT:$l\"; else sleep 1; fi\n      done\nEOF\n",
     [chk('Pod 가 Running 이다', '[ "$(' + P('echoer', '{.status.phase}') + ')" = Running ]'),
      chk('토큰 파일을 건드리지 않았다', '[ -s /tmp/token.txt ] && [ "$(cat /tmp/token.txt)" = "$(cat /tmp/.s695_tok)" ]'),
      chk('컨테이너가 받은 입력이 로그에 GOT: 와 함께 나온다', 't=$(cat /tmp/token.txt); ' + K + ' logs echoer | grep -qx "GOT:$t"'),
      chk('컨테이너는 처음 그대로 한 번도 재시작하지 않았다', '[ "$(' + P('echoer', '{.status.containerStatuses[0].restartCount}') + ')" = 0 ]')])
# 8
b.choice('Deployment 의 컨테이너가 정상 종료하면', 'Deployment 로 띄운 컨테이너의 프로세스가 **종료 코드 0 으로 정상 종료**했습니다. 이때 일어나는 일로 **알맞은** 것은?', '6번 실습에서 Pod 의 RESTARTS 와 직전 종료 상태가 어땠는지 떠올려 보세요.',
         ['재시작 정책이 Always 라서 다시 시작되고, 반복되면 CrashLoopBackOff 가 된다', '성공으로 끝났으므로 Pod 는 Completed 로 남고, Deployment 가 복제본 수를 0 으로 줄인다', 'Deployment 가 같은 명령을 한 번만 실행하는 Job 을 대신 만들어 거기에 넘긴다', '종료 코드가 0 이면 재시작하지 않고, 0 이 아닐 때만 다시 시작하도록 동작한다'], 0,
         'Deployment 가 만드는 Pod 의 재시작 정책은 Always 로 고정이라 성공으로 끝나도 컨테이너를 다시 시작합니다. 직전 종료 상태는 reason Completed, 종료 코드 0 이고, 이것이 짧은 간격으로 반복되면 대기 시간이 늘어나며 CrashLoopBackOff 로 보입니다. 한 번 실행하고 끝나는 작업은 Job 이 맞고, 종료 코드에 따라 재시작을 가르는 것은 OnFailure 정책(Job·단독 Pod)입니다.')
# 9
b.fill('이름 뒤의 말을 명령으로 넣는 스위치', '`kubectl run` 에서 `--` 뒤에 쓴 `sleep 3600` 을 이미지의 기본 명령을 **대체하는 command** 로 넣으려고 합니다. 빈칸에 알맞은 스위치를 고르세요.', '스위치가 없으면 `--` 뒤의 말은 기본 명령 뒤에 붙는 인자가 됩니다.',
       'kubectl run job1 --image=busybox:1.36 --restart=Never {0} -- sleep 3600', ['--command', '--args', '--entrypoint', '--exec', '--cmd'], [0],
       '`kubectl run` 은 `--` 뒤의 말을 기본으로 컨테이너의 `args` 로 넣습니다. `--command` 를 붙이면 같은 말이 `command` 로 들어가 이미지의 ENTRYPOINT 를 대체합니다. 다른 이름의 스위치는 `kubectl run` 에 없습니다.')
# 10
b.order('Deployment 로 띄운 한 번짜리 작업을 Job 으로 옮기는 순서', '정상 종료하는 작업을 Deployment 로 띄워 Pod 가 끝없이 다시 뜨는 상황을 정리합니다. 이상을 알아채는 것부터 끝까지 일어나야 하는 순서로 놓으세요. 작업이 한 번이라도 끝까지 돌았다는 것을 확인한 뒤에 Deployment 를 지우고, 원인을 읽은 뒤에 Job 을 만듭니다.', '알아채기, 원인 읽기, 새 방법 시도, 옛것 정리가 서로 어떤 관계인지 생각해 보세요.',
         ['kubectl wait 로 Job 이 완료될 때까지 기다린다', 'kubectl get pods 에서 RESTARTS 가 계속 늘고 CrashLoopBackOff 로 보이는 것을 확인한다', 'Deployment 를 지워 반복 실행을 끝낸다', 'Deployment 에 적힌 명령으로 Job 을 만들어 실행한다', 'Pod 의 직전 종료 상태에서 reason 이 Completed 이고 종료 코드가 0 인 것을 읽는다'], [1, 4, 3, 0, 2],
         '먼저 get 으로 이상(끝없는 재시작)을 알아채고, 직전 종료 상태에서 실패가 아니라 정상 종료라는 원인을 읽습니다. 그다음 같은 명령의 Job 을 만들어 끝까지 도는 것을 기다려 확인하고, 마지막에 Deployment 를 지웁니다. 먼저 지우면 작업이 한 번도 끝까지 돈 적 없이 사라질 수 있습니다.')

if __name__ == '__main__':
    preview(b)
