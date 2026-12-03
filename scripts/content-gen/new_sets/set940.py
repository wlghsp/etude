import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 940: k8s 단원 63 쉬운 실습. 퀴즈 198·306(Pod 스펙 필드 읽기: command·args, startupProbe, shareProcessNamespace ...) 바로 뒤에 둔다.
# 근거: docs/research/k8s_books_2026-12-03.md 후보 1 (KiA2 5·6장 Pod 실행과 수명주기, KP 4장 Health Probe 의 관점 참고, 문장은 새로 씀).
# 비교한 세트: 483:1·2(command·args, $(VAR) 를 YAML 로 쓰기, 단원 64), 808:4(느린 앱이 liveness 에 죽는 진단, 심화), 672:5(네이티브 사이드카),
#   496·633(shareProcessNamespace 를 디버깅 수단으로), 695·799(kubectl run 옵션 일부).
# 새 각도: kubectl run --command 로 command 와 args 가 어디에 들어가는지 YAML 을 쓰지 않고 확인, 받은 파일에 startupProbe 한 덩어리만 더하기,
#   shareProcessNamespace 를 켜고 옆 컨테이너의 프로세스를 직접 보기.
# 겹침(받아들임): 2번은 654:6·487:6·808:4 와 같은 개념이지만 그쪽은 Deployment 에서 시간을 맞추는 심화·진단이고, 여기는 받은 YAML 에 한 덩어리만 더하는 입문이다.
#   3번은 496:7·198 이 공유된 목록을 '읽는' 쪽이고, 여기는 필드를 직접 켜는 쪽이다. 1번 --command 는 695:5·799 의 run 옵션 일부와 겹치나 command/args 위치만 묻는다.
# 풀이는 verify 가 그대로 실행하므로 YAML 고치기도 sed 한 줄로 적는다(GNU·busybox sed 모두 치환 안 \n 을 줄바꿈으로 받는다).
# 허점(받아들임): 2번은 startupProbe 의 검사 명령은 묻지 않고 시간 여유(주기 × 실패 허용)만 본다. 입문 과제라 그 이상 막지 않는다.
# 이미지는 quest-images.txt 의 busybox:1.36 만 쓴다. 모든 Pod 는 terminationGracePeriodSeconds 1, CPU 요청 5m.

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt /tmp/*.yaml; "
         "kubectl delete pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

# 2: 시작에 12초 걸리는데 liveness 가 6초 만에 죽이는 Pod. 파일을 주고 Pod 도 띄워 증상을 보여 준다
SLOW_YAML = f"""cat > /tmp/slow.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: slow
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: app
    image: busybox:1.36
    {RES}
    command: [sh, -c, 'sleep 12; touch /tmp/started; exec sleep 7200']
    livenessProbe:
      exec:
        command: [cat, /tmp/started]
      periodSeconds: 3
      failureThreshold: 2
EOF
kubectl apply {N} -f /tmp/slow.yaml >/dev/null
for i in $(seq 1 60); do r=$(kubectl get pod slow {N} -o jsonpath='{{.status.containerStatuses[0].restartCount}}' 2>/dev/null); [ "${{r:-0}}" -ge 1 ] && break; sleep 1; done"""
SLOWGET = "kubectl get pod slow " + N + " -o jsonpath="

# 3: 컨테이너 둘인 Pod. 파일만 준다
PAIR_YAML = f"""cat > /tmp/pair.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: pair
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: app
    image: busybox:1.36
    {RES}
    command: [sleep, '1234']
  - name: helper
    image: busybox:1.36
    {RES}
    command: [sleep, '7200']
EOF"""

b = SetBuilder(940, 'Pod 스펙 손연습: run 으로 command 넣기, 느린 앱에 startupProbe, 옆 컨테이너 프로세스 보기',
               '앞 퀴즈에서 읽은 Pod 스펙 필드를 직접 써 봅니다. `kubectl run` 으로 command 와 args 가 어디에 들어가는지 확인하고, 시작이 느린 앱에 startupProbe 를 달아 재시작을 멈추고, 프로세스 목록을 함께 쓰는 Pod 에서 옆 컨테이너의 프로세스를 봅니다. 한 문제에 한 가지씩이에요.',
               'k8s', 'k8s', 63, 0, '🧩',
               [{"title": "컨테이너의 커맨드와 인자 정의하기", "url": "https://kubernetes.io/docs/tasks/inject-data-application/define-command-argument-container/"},
                {"title": "Liveness, Readiness, Startup 프로브 설정하기", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/"},
                {"title": "Pod 의 컨테이너끼리 프로세스 네임스페이스 공유하기", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/share-process-namespace/"}], 940)
b.use_case = '시작이 느린 앱이 다 뜨기도 전에 재시작될 때, 그리고 이미지의 시작 명령을 바꿔 한 번만 돌려 볼 때 써요.'

# 1
b.nt('kubectl run 으로 command 넣기',
     '`busybox:1.36` 이미지로 Pod `once` 를 만드세요. 이 Pod 는 **`echo ready` 를 command 로** 한 번 실행하고 끝나야 합니다(다시 시작하지 않음). 그러니까 Pod 스펙의 `command` 가 `["echo","ready"]` 이고 `args` 는 비어 있어야 합니다.',
     '`kubectl run` 에서 `--` 뒤에 적은 것은 기본으로 `args` 에 들어갑니다. `command` 에 넣게 하는 옵션이 따로 있어요. 다시 시작하지 않게 하는 옵션은 `--restart=Never` 입니다.',
     "kubectl run once --image=busybox:1.36 --restart=Never --command -- echo ready\n"
     "kubectl get pod once -o jsonpath='{.spec.containers[0].command} {.spec.containers[0].args}'; echo\n"
     "kubectl logs once\n\n"
     "# --command 가 없으면 echo ready 가 args 로 들어간다. busybox 처럼 ENTRYPOINT 가 없는 이미지는 그래도 같은 결과지만, ENTRYPOINT 가 있는 이미지는 그 뒤에 인자로 붙는다",
     CLEAN,
     [chk('command 가 echo ready 다', '[ "$(kubectl get pod once ' + N + ' -o jsonpath=\'{.spec.containers[0].command}\' 2>/dev/null)" = \'["echo","ready"]\' ]'),
      chk('args 는 비어 있다', '[ -z "$(kubectl get pod once ' + N + ' -o jsonpath=\'{.spec.containers[0].args}\' 2>/dev/null)" ]'),
      chk('다시 시작하지 않는 Pod 다', '[ "$(kubectl get pod once ' + N + ' -o jsonpath=\'{.spec.restartPolicy}\' 2>/dev/null)" = Never ]'),
      chk('로그에 ready 가 찍혔다', 'for i in 1 2 3 4 5; do [ "$(kubectl logs once ' + N + ' 2>/dev/null)" = ready ] && break; sleep 1; done; [ "$(kubectl logs once ' + N + ' 2>/dev/null)" = ready ]')])

# 2
b.nt('느린 앱에 startupProbe 달기',
     '`/tmp/slow.yaml` 에 **startupProbe 만 더해**(livenessProbe 와 command 는 그대로) Pod `slow` 를 다시 만들어, 재시작 없이 Ready 가 되게 하세요. 지금은 앱이 준비되는 데 **12초쯤** 걸리는데 livenessProbe 가 그 전에 실패로 보고 컨테이너를 죽여서 계속 재시작합니다. 앱이 **20초 안에는** 준비되면 된다고 보고 여유를 주세요.\n\nPod 의 프로브는 고칠 수 없는 필드라서 지우고 다시 만들어야 합니다. 다시 만든 Pod 가 Ready 가 될 때까지 기다린 뒤 끝내세요.',
     'startupProbe 는 livenessProbe 와 같은 모양으로 쓰고, livenessProbe 와 같은 파일 확인을 해도 됩니다. 주는 여유는 `periodSeconds × failureThreshold` 입니다(예: 2초마다, 10번까지). Pod 를 지운 뒤 `kubectl apply -f`, 그다음 `kubectl wait --for=condition=Ready` 로 기다리세요.',
     "# livenessProbe 바로 위에 startupProbe 를 더한다(편집기로 고쳐도 된다)\n"
     "sed -i 's#^    livenessProbe:#    startupProbe:\\n      exec:\\n        command: [cat, /tmp/started]\\n      periodSeconds: 2\\n      failureThreshold: 10\\n    livenessProbe:#' /tmp/slow.yaml\n"
     "kubectl delete pod slow --grace-period=1\n"
     "kubectl apply -f /tmp/slow.yaml\n"
     "kubectl wait --for=condition=Ready pod/slow --timeout=60s\n"
     "kubectl get pod slow\n\n"
     "# startupProbe 가 성공하기 전에는 livenessProbe 가 돌지 않는다. 시작이 느린 앱에 liveness 의 기다림을 늘리는 대신 시작 구간만 따로 봐 준다",
     CLEAN + "\n" + SLOW_YAML,
     [chk('startupProbe 가 20초 이상 기다려 준다', 'p=$(' + SLOWGET + '\'{.spec.containers[0].startupProbe.periodSeconds}\' 2>/dev/null); f=$(' + SLOWGET + '\'{.spec.containers[0].startupProbe.failureThreshold}\' 2>/dev/null); [ -n "$p" ] && [ -n "$f" ] && [ $((p * f)) -ge 20 ]'),
      chk('livenessProbe 와 command 는 그대로다', '[ "$(' + SLOWGET + '\'{.spec.containers[0].livenessProbe.periodSeconds}/{.spec.containers[0].livenessProbe.failureThreshold}\' 2>/dev/null)" = 3/2 ] && ' + SLOWGET + '\'{.spec.containers[0].command}\' 2>/dev/null | grep -q "sleep 12"'),
      chk('다시 만든 Pod 가 재시작 없이 Ready 다', '[ "$(' + SLOWGET + '\'{.status.containerStatuses[0].ready}/{.status.containerStatuses[0].restartCount}\' 2>/dev/null)" = true/0 ]')])

# 3
b.nt('옆 컨테이너의 프로세스 보기',
     '`/tmp/pair.yaml` 을 고쳐 **두 컨테이너(`app`, `helper`)가 프로세스 목록을 함께 쓰는** Pod `pair` 를 만들고, `helper` 에서 실행한 `ps` 결과를 `/tmp/ps.txt` 에 저장하세요. 결과에 `app` 의 `sleep 1234` 가 보여야 합니다. 파일 그대로 만들면 `helper` 의 `ps` 에는 자기 프로세스만 보입니다.',
     'Pod 스펙(`spec`) 바로 아래에 프로세스 네임스페이스를 함께 쓰는 필드를 `true` 로 둡니다. 이름은 `share` 로 시작해요. 특정 컨테이너에서 명령을 실행할 때는 `kubectl exec pair -c helper -- ps` 처럼 `-c` 를 씁니다.',
     "sed -i 's#^spec:#spec:\\n  shareProcessNamespace: true#' /tmp/pair.yaml   # spec: 아래에 한 줄 더한다\n"
     "kubectl apply -f /tmp/pair.yaml\n"
     "kubectl wait --for=condition=Ready pod/pair --timeout=60s\n"
     "kubectl exec pair -c helper -- ps > /tmp/ps.txt\n"
     "cat /tmp/ps.txt\n\n"
     "# 함께 쓰면 PID 1 은 Pod 를 붙잡아 두는 pause 프로세스가 되고, 옆 컨테이너의 프로세스가 보인다. 디버깅 컨테이너를 붙일 때 이 성질을 쓴다",
     CLEAN + "\n" + PAIR_YAML,
     [chk('Pod 가 프로세스 목록을 함께 쓴다', '[ "$(kubectl get pod pair ' + N + ' -o jsonpath=\'{.spec.shareProcessNamespace}\' 2>/dev/null)" = true ]'),
      chk('helper 에서 app 의 프로세스가 보인다', 'kubectl exec pair ' + N + ' -c helper -- ps 2>/dev/null | grep -q "sleep 1234"'),
      chk('/tmp/ps.txt 에 app 의 프로세스가 있다', 'grep -q "sleep 1234" /tmp/ps.txt 2>/dev/null')])

b.choice('startupProbe 가 주는 시간',
         '컨테이너에 `startupProbe: {periodSeconds: 5, failureThreshold: 6}` 을 달았습니다. 앱이 준비되는 데 **40초**가 걸린다면 어떻게 될까요?',
         '여유 시간은 주기 × 실패 허용 횟수입니다.',
         ['약 30초 뒤 컨테이너가 다시 시작되고, 이 일이 반복된다', '40초를 기다린 뒤 정상으로 Ready 가 된다', 'startupProbe 가 실패하면 livenessProbe 가 대신 판단해 계속 기다린다', 'Pod 가 Pending 으로 돌아간다'], 0,
         '여유는 5초 × 6번 = 약 30초입니다. 그 안에 성공하지 못하면 kubelet 이 컨테이너를 다시 시작하고, 다시 시작해도 40초가 걸리므로 계속 재시작합니다. 시작 시간보다 넉넉하게 `periodSeconds × failureThreshold` 를 잡아야 합니다.')

b.fill('startupProbe 여유 계산하기',
       '앱이 준비되는 데 길어야 **40초** 걸립니다. `startupProbe` 의 `periodSeconds` 를 5 로 둘 때 `failureThreshold` 는 **적어도** 얼마여야 할까요?',
       '여유 시간은 주기 × 실패 허용 횟수입니다.',
       "startupProbe:\n  periodSeconds: 5\n  failureThreshold: {0}", ['8', '6', '4', '40'], [0],
       '5초 × 8번 = 40초라서 8 이상이어야 40초 안에 준비되는 앱을 죽이지 않습니다. 6 은 30초, 4 는 20초라 모자랍니다. 40 으로 두면 200초까지 기다려 실제로 멈춘 앱을 늦게 알아챕니다. 실제로는 재는 값보다 조금 넉넉하게 잡습니다.')

b.choice('함께 쓰는 프로세스 목록의 PID 1',
         '`shareProcessNamespace: true` 인 Pod 의 한 컨테이너에서 `ps` 를 실행했습니다. **PID 1** 에는 무엇이 보일까요?',
         '3번에서 저장한 /tmp/ps.txt 의 첫 프로세스를 떠올려 보세요.',
         ['Pod 를 붙잡아 두는 pause 프로세스', '`ps` 를 실행한 그 컨테이너의 첫 명령', '먼저 시작한 컨테이너의 첫 명령', '노드의 init(systemd)'], 0,
         '프로세스 네임스페이스를 함께 쓰면 Pod 마다 있는 pause(인프라) 컨테이너의 프로세스가 PID 1 이 되고, 각 컨테이너의 첫 명령은 1 이 아닌 번호를 받습니다. 그래서 앱이 PID 1 이라고 가정한 신호 처리가 달라질 수 있습니다. 노드의 프로세스는 보이지 않습니다.')

if __name__ == '__main__':
    preview(b)
