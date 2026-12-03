import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 942: k8s 단원 64 쉬운 실습. 퀴즈 211·310(kubectl 도구 모음: cp, wait, replace·--force, diff ...) 바로 뒤에 둔다.
# 근거: docs/research/k8s_books_2026-12-03.md 후보 3 (KiA2 5장의 Pod 와 파일 주고받기 관점 참고, 문장은 새로 씀). STATE "64 의 cp·wait 뒤 단원에 맞는 쉬운 실습이 없음".
# 비교한 세트: 824:4(로컬 → Pod 로 올리기), 484:7·771(Pod 에서 꺼내 오기, 심화), 756:1(만든 직후 기다리기), 672·740·813(replace --force, 심화).
# 겹침(받아들임): 입문이라 쓰는 명령은 겹치지만 각도를 바꿨다.
# 새 각도: Pod 안 로그 파일을 꺼내 오기(내용은 실행마다 다르다), Job 이 끝날 때까지 wait 로 기다린 뒤에만 얻을 수 있는 결과 읽기,
#   apply 로는 바뀌지 않는 Pod 필드를 replace --force 로 지우고 다시 만들기.
# 이미지는 quest-images.txt 의 busybox:1.36 만 쓴다. 모든 Pod 는 terminationGracePeriodSeconds 1, CPU 요청 5m.

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt /tmp/*.log /tmp/*.yaml; "
         "kubectl delete job,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

# 1: 실행마다 다른 내용의 로그 파일을 쓰는 Pod
LOGGER = CLEAN + f"""
cat <<'EOF' | kubectl apply {N} -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {{name: logger}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sh, -c, 'mkdir -p /var/log/app; for i in 1 2 3; do echo "order $i $(head -c 6 /dev/urandom | od -An -tx1 | tr -dc 0-9a-f)" >> /var/log/app/app.log; done; exec sleep 7200']
EOF
kubectl wait --for=condition=Ready pod/logger {N} --timeout=90s >/dev/null 2>&1
sleep 1"""
INPOD = "kubectl exec logger " + N + " -- cat /var/log/app/app.log 2>/dev/null"

# 2: 8초 뒤에야 결과를 찍는 Job. setup 은 기다리지 않는다
REPORT = CLEAN + f"""
cat <<'EOF' | kubectl apply {N} -f - >/dev/null
apiVersion: batch/v1
kind: Job
metadata: {{name: report}}
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        {RES}
        command: [sh, -c, 'echo started; sleep 8; echo "total $(head -c 4 /dev/urandom | od -An -tu4 | tr -dc 0-9)"']
EOF"""

# 3: 옛 명령으로 떠 있는 Pod 와, 명령을 바꾼 파일
OLD = f"""apiVersion: v1
kind: Pod
metadata:
  name: worker
  labels: {{app: worker}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sh, -c, 'echo mode=old; exec sleep 7200']"""
WORKER = (CLEAN + "\ncat > /tmp/worker.yaml <<'EOF'\n" + OLD + "\nEOF\n"
          "kubectl apply " + N + " -f /tmp/worker.yaml >/dev/null\n"
          "kubectl wait --for=condition=Ready pod/worker " + N + " --timeout=90s >/dev/null 2>&1\n"
          "kubectl get pod worker " + N + " -o jsonpath='{.metadata.uid}' > /tmp/.s942_uid\n"
          "sed -i 's/mode=old/mode=new/' /tmp/worker.yaml")

b = SetBuilder(942, 'kubectl 도구 손연습: Pod 에서 파일 꺼내 오기, 끝날 때까지 기다리기, 지우고 다시 만들기',
               '앞 퀴즈에서 읽은 kubectl 도구를 직접 써 봅니다. `kubectl cp` 로 Pod 안의 로그 파일을 꺼내 오고, `kubectl wait` 로 Job 이 끝날 때까지 기다려 결과를 읽고, apply 로는 바뀌지 않는 Pod 를 `replace --force` 로 다시 만듭니다. 한 문제에 한 가지씩이에요.',
               'k8s', 'k8s', 64, 0, '🧰',
               [{"title": "kubectl cp", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_cp/"},
                {"title": "kubectl wait", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_wait/"},
                {"title": "kubectl replace", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_replace/"}], 942)
b.use_case = '장애 난 Pod 의 로그 파일을 내 PC 로 가져오거나, 배치 작업이 끝나기를 스크립트에서 기다릴 때 써요.'

# 1
b.nt('Pod 안의 로그 파일 꺼내 오기',
     'Pod `logger` 안의 `/var/log/app/app.log` 를 내 터미널의 `/tmp/app.log` 로 복사하세요. 이 앱은 로그를 화면이 아니라 파일에만 써서 `kubectl logs` 로는 보이지 않습니다.',
     '`kubectl cp` 는 `Pod이름:경로` 를 앞에, 내 쪽 경로를 뒤에 쓰면 Pod 에서 꺼내 옵니다. 컨테이너 안에 `tar` 가 있어야 하는데 busybox 에는 있어요.',
     "kubectl cp logger:/var/log/app/app.log /tmp/app.log\n"
     "cat /tmp/app.log\n\n"
     "# 앞뒤 순서만 바꾸면 내 파일을 Pod 로 올린다. Pod 쪽 경로가 / 로 시작하면 tar 가 앞의 / 를 뗐다는 안내를 낼 수 있지만 복사는 된다",
     LOGGER,
     [chk('파일을 가져왔다', '[ -s /tmp/app.log ]'),
      chk('Pod 안의 로그와 내용이 같다', 'e=$(' + INPOD + '); [ -n "$e" ] && [ "$(cat /tmp/app.log)" = "$e" ]')])

# 2
b.nt('Job 이 끝날 때까지 기다렸다가 결과 읽기',
     'Job `report` 가 **끝날 때까지 기다린 뒤**, 그 로그 전체를 `/tmp/report.txt` 에 저장하세요. 이 Job 은 시작하고 8초쯤 지나야 마지막 줄(`total 숫자`)을 찍습니다.',
     '`kubectl wait --for=condition=complete job/report` 는 Job 이 끝나면 돌아옵니다. 시간 상한은 `--timeout=60s` 처럼 줍니다. 그다음 `kubectl logs job/report` 로 로그를 읽으세요.',
     "kubectl wait --for=condition=complete job/report --timeout=60s\n"
     "kubectl logs job/report > /tmp/report.txt\n"
     "cat /tmp/report.txt\n\n"
     "# sleep 으로 어림잡아 기다리면 느린 날에는 덜 끝난 결과를 읽는다. wait 은 조건이 맞을 때 바로 돌아오고, 시간 안에 안 되면 실패로 끝나 스크립트가 알아챈다",
     REPORT,
     [chk('로그를 저장했다', '[ -s /tmp/report.txt ]'),
      chk('Job 이 끝난 뒤의 결과가 들어 있다', 't=$(kubectl logs job/report ' + N + ' 2>/dev/null | grep "^total "); [ -n "$t" ] && grep -qx "$t" /tmp/report.txt')])

# 3
b.nt('바꿀 수 없는 Pod 를 지우고 다시 만들기',
     '`/tmp/worker.yaml` 대로 Pod `worker` 를 다시 만들어, 새 Pod 가 `mode=new` 를 찍게 하세요. 파일의 명령은 이미 고쳐 두었지만 Pod 의 명령은 만든 뒤에 바꿀 수 없어서 `kubectl apply` 는 거부됩니다.',
     '`kubectl replace --force -f 파일` 은 같은 이름의 오브젝트를 지운 뒤 파일대로 다시 만듭니다. 다시 만든 뒤 Ready 를 기다리고 로그를 보세요.',
     "kubectl apply -f /tmp/worker.yaml || true   # 거부되는 것을 먼저 본다\n"
     "kubectl replace --force -f /tmp/worker.yaml\n"
     "kubectl wait --for=condition=Ready pod/worker --timeout=60s\n"
     "kubectl logs worker\n\n"
     "# replace --force 는 지우고 만드는 것이라 Pod 이름은 같아도 다른 Pod(새 UID)다. Deployment 가 관리하는 Pod 라면 템플릿을 고치는 것이 맞다",
     WORKER,
     [chk('같은 이름의 새 Pod 다', 'u=$(kubectl get pod worker ' + N + ' -o jsonpath=\'{.metadata.uid}\' 2>/dev/null); [ -n "$u" ] && [ -s /tmp/.s942_uid ] && [ "$u" != "$(cat /tmp/.s942_uid)" ]'),
      chk('새 Pod 가 바뀐 명령으로 돈다', 'for i in 1 2 3 4 5; do kubectl logs worker ' + N + ' 2>/dev/null | grep -qx mode=new && break; sleep 1; done; kubectl logs worker ' + N + ' 2>/dev/null | grep -qx mode=new')])

b.choice('sleep 대신 wait 를 쓰는 까닭',
         '배포 스크립트에서 Job 이 끝나기를 `sleep 30` 으로 기다리던 것을 `kubectl wait --for=condition=complete job/x --timeout=120s` 로 바꿨습니다. 무엇이 좋아질까요?',
         '2번에서 wait 이 언제 돌아왔는지 떠올려 보세요.',
         ['끝나면 바로 넘어가고, 시간 안에 안 끝나면 실패로 알려 준다', 'Job 이 더 빨리 실행되도록 클러스터에 알려 준다', '실패한 Job 을 자동으로 다시 실행해 준다', '120초 동안 무조건 기다려 결과를 더 정확히 만든다'], 0,
         'wait 은 조건이 맞는 순간 돌아오고, 시간 상한을 넘기면 0 이 아닌 종료 코드로 끝나 스크립트가 실패를 알아챌 수 있습니다. Job 실행 속도나 재시도에는 관여하지 않습니다.')

b.fill('Pod 에서 꺼내 오는 cp', 'Pod `logger` 안의 파일을 내 쪽 `/tmp/app.log` 로 가져오는 명령입니다. 빈칸을 채우세요.', 'Pod 쪽 경로는 "Pod이름:경로" 모양입니다.',
       "kubectl cp {0} /tmp/app.log", ['logger:/var/log/app/app.log', 'pod/logger/var/log/app/app.log', '/var/log/app/app.log:logger', 'logger@/var/log/app/app.log'], [0],
       '`kubectl cp` 에서 Pod 쪽은 `Pod이름:경로`(다른 네임스페이스면 `네임스페이스/Pod이름:경로`)로 씁니다. 앞이 원본, 뒤가 대상이라 순서를 바꾸면 올리기가 됩니다.')

if __name__ == '__main__':
    preview(b)
