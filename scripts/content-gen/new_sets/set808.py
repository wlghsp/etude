import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 808: 컨테이너가 시작하지 못하거나 계속 재시작할 때, Pod 상태·로그·이벤트에서 이유를 읽고 가장 작게 고치기 (단원 64 실습 8).
# 비교한 기존 세트(DB 의 k8s 터미널 전체 + 같은 단원 짝 483·654·672·695·713·756 + 형제 파일 641~805 의 과제·퀴즈 제목):
#  - 483(command·args 만들기, restartPolicy Never/OnFailure 만들기, lastState 읽기)·713(실행 권한 없는 스크립트, 127)·695(종료 코드의 신호, 끝나는 작업을 Deployment 로)
#    ·654(성급한 liveness 의 시간 고치기, 컨테이너별 재시작)·756(재시작 이유가 점검인가 스스로 종료인가)·805(Error 로 보이는 Pod 가르기)·771(지워진 Pod 의 재시작 이유)은 이 세트가 건드리지 않는다.
#  새로운 점(각 과제의 같은 도구·같은 상황은 위에 없다. 모두 setup 이 만든 실제 Pod 에서 읽고 고치며, 채점은 클러스터의 Pod·프로세스·로그로 한다):
#  1 ConfigMap 스크립트를 직접 실행하는데 첫 줄(인터프리터 지정)이 없어 exec format error(종료 코드 255, 이유는 로그에만 있다). 713 은 실행 비트(126)·없는 명령(127), 791:2 는 비트·CRLF.
#  2 ENTRYPOINT 가 있는 이미지에 args 만 넘겨 엔트리포인트 스크립트가 첫 인자를 옵션으로 읽고 종료 코드 2. 483:1·198·214·311 은 command/args 를 "만드는" 문제. 여기는 이미지의 준비 스크립트를 살린 채 고친다.
#  3 command: [sh, -c] 에 args 를 줄마다 나눠 적어, 둘째 칸이 $0 이 되어 아무 일도 안 하고 종료 코드 0 으로 반복(CrashLoopBackOff 인데 오류가 없다). 695:6 은 끝나는 앱을 Deployment 로 띄운 설계 문제.
#  4 느리게 뜨는 앱(20~30초, 매번 다름)을 liveness 가 죽인다. 654:6·487:6·306 은 시간을 늘리거나 startupProbe 를 "달아 보는" 것. 여기는 liveness 를 15초 이하로 팽팽하게 유지하고 초기 지연도 못 늘리게 해 startupProbe 만 통과시킨다.
#  5 readiness 가 엉뚱한(항상 열려 있는 보조 컨테이너) 포트를 봐서 앱이 뜨기 전에 Ready. 771:3(Ready 못 하는 컨테이너 찾기)·735:5(404 로 Ready 못 함)·670:3·23:6 은 "Ready 가 안 되는" 쪽. 여기는 "너무 일찍 되는" 쪽이고, 채점은 Ready 가 된 시각과 앱이 열린 시각의 간격으로 한다.
#  6 Job 의 Never 는 시도마다 새 Pod(빈 emptyDir)라 이어 쓰는 작업이 영영 성공하지 못한다. 483:4·5 는 Pod 의 정책을 만들어 보는 것, 233·493 은 backoffLimit·deadline, 654:5 는 맨 Pod 의 emptyDir. 여기는 이미 실패한 Job 의 정책을 바꿔 다시 만든다.
#  7 containerPort 이름과 프로브 포트 이름이 달라 "unknown state" 이벤트만 남고 READY 0/1·재시작 없음(liveness 는 오류가 나도 죽이지 않는다). Service 의 이름 있는 targetPort 도 같은 이름을 본다. 499:9·701:6 은 이름을 쓰는 법.
#  퀴즈: 점검이 오류(unknown)일 때 liveness 는 죽이지 않는다(실측), 첫 줄 인터프리터 지정, nginx 이미지 시작 스크립트의 순서(실제 로그와 PID 1 로 확인).
# 학습자 셸의 기본 네임스페이스는 $NS, 샌드박스는 python3·jq 가 없다(alpine busybox, date -d 는 'YYYY-MM-DD hh:mm:ss' 만 읽는다). 이미지는 busybox:1.36, nginx:1.27-alpine 만 쓴다(quest-images.txt 에 있음).
# 만든 객체에는 라벨 lab=s808 을 붙이고 setup 이 먼저 치운다(쿼터 pods=12 보호). 종료 유예는 1초로 둔다.

K = 'kubectl -n "$NS"'
CLEAN = (K + " delete deployment,pod,job,service,configmap -l lab=s808 --ignore-not-found --grace-period=1 --wait=false >/dev/null 2>&1\n"
         + K + " delete job warmup --ignore-not-found --wait=false >/dev/null 2>&1\n"
         "rm -f /tmp/warmup.yaml\n"
         "for i in $(seq 1 40); do [ -z \"$(" + K + " get pod -l lab=s808 -o name 2>/dev/null)\" ] && break; sleep 1; done\n")
RES = "        resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 64Mi}}\n"

# 지워지는 중이 아닌 Pod 한 줄씩: 이름|준비,재시작,실행;(컨테이너마다)
LIST_TPL = (r'{{range .items}}{{if not .metadata.deletionTimestamp}}{{.metadata.name}}|{{range .status.containerStatuses}}'
            r'{{.ready}},{{.restartCount}},{{if .state.running}}run{{else}}no{{end}};{{end}}{{"\n"}}{{end}}{{end}}')
NAME_TPL = r'{{range .items}}{{if not .metadata.deletionTimestamp}}{{.metadata.name}}{{"\n"}}{{end}}{{end}}'
def NAMES(sel): return K + " get pods -l " + sel + " -o go-template='" + NAME_TPL + "'"
def READY(sel, n, zero=True):
    ok = '(true,0,run;)+' if zero else '(true,[0-9]+,run;)+'
    return ('o=$(' + K + ' get pods -l ' + sel + " -o go-template='" + LIST_TPL + "'); "
            '[ "$(printf %s "$o" | grep -c .)" = ' + str(n) + ' ] && ! printf %s "$o" | grep -Ev "[|]' + ok + '$" | grep -q .')
# 모든 Pod 에 대해 명령을 돌려 하나라도 실패하면 실패
def EACH(sel, body): return 'ok=1; for p in $(' + NAMES(sel) + '); do ' + body + ' || ok=0; done; [ $ok = 1 ]'
# 같은 명령을 최대 3번(1초 간격) 시도한다. Service 로 가는 길이 막 바뀐 직후의 한두 번 실패를 견딘다
def RETRY(cmd): return 'ok=0; for t in 1 2 3; do ' + cmd + ' && { ok=1; break; }; sleep 1; done; [ $ok = 1 ]'
def DEP(name, path): return K + ' get deploy ' + name + " -o jsonpath='" + path + "'"

def DEPLOY(name, replicas, image, pod_extra, res=RES):
    return f"""cat <<'EOF' | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
  labels: {{lab: s808}}
spec:
  replicas: {replicas}
  selector:
    matchLabels: {{app: {name}}}
  template:
    metadata:
      labels: {{app: {name}, lab: s808}}
    spec:
      terminationGracePeriodSeconds: 1
{pod_extra}EOF
"""

# 어떤 Pod 가 한 번이라도 끝난(재시작한) 뒤까지 기다린다. 최대 n 초
def WAIT_RESTART(app, n=60):
    return ("for i in $(seq 1 " + str(n) + "); do "
            "r=$(" + K + " get pods -l app=" + app + " -o jsonpath='{.items[0].status.containerStatuses[0].lastState.terminated.exitCode}{.items[0].status.containerStatuses[0].state.terminated.exitCode}' 2>/dev/null); "
            "[ -n \"$r\" ] && break; sleep 1; done\n")

b = SetBuilder(808, '컨테이너가 뜨지 못하거나 계속 재시작할 때: 첫 줄이 없는 스크립트, 엔트리포인트와 args, 나뉜 명령, 느린 앱과 liveness, 너무 일찍 Ready, 재시도 Job, 프로브 포트 이름',
               'Pod 상태·종료 코드·로그·이벤트에서 이유를 읽고 가장 작게 고칩니다. 스크립트를 실행 파일로 지정했는데 exec format error 로 끝나는 Pod, 이미지의 시작 스크립트에 args 만 넘겨 종료 코드 2 로 끝나는 nginx, 명령을 줄마다 나눠 적어 오류 없이 Completed 만 반복하는 Pod, 느리게 뜨는 앱을 liveness 가 죽이는 문제, 앱이 뜨기 전에 Ready 가 되는 readiness, Never 정책 때문에 영영 성공하지 못하는 Job, 프로브 포트 이름이 어긋나 READY 가 오르지 않는 Pod 를 직접 고쳐 봅니다.',
               'k8s', 'k8s', 64, 90, '🔁',
               [{"title": "Pod 와 컨테이너의 상태 읽기", "url": "https://kubernetes.io/docs/tasks/debug/debug-application/determine-reason-pod-failure/"},
                {"title": "Liveness, Readiness, Startup 프로브", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/"},
                {"title": "컨테이너에 명령과 인자 정의하기", "url": "https://kubernetes.io/docs/tasks/inject-data-application/define-command-argument-container/"},
                {"title": "Job", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"}], 808)

# ───────────────────────── 1: 첫 줄이 없는 스크립트
S1 = CLEAN + DEPLOY('report', 2, 'busybox:1.36', """      containers:
      - name: main
        image: busybox:1.36
        command: ["/scripts/run.sh"]
""" + RES + """        volumeMounts: [{name: script, mountPath: /scripts}]
      volumes:
      - name: script
        configMap: {name: report-script, defaultMode: 0755}
""").replace('cat <<\'EOF\' | kubectl apply', """cat <<'EOF' | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: v1
kind: ConfigMap
metadata:
  name: report-script
  labels: {lab: s808}
data:
  run.sh: |
    echo "report ready on $(hostname)"
    exec sleep 7200
EOF
cat <<'EOF' | kubectl apply""", 1) + WAIT_RESTART('report')
BODY1 = 'echo "report ready on $(hostname)"\nexec sleep 7200'
b.nt('ConfigMap 의 스크립트를 실행 파일로 지정했더니 Pod 가 계속 Error 로 끝난다',
     'Deployment `report`(Pod 2개)는 ConfigMap `report-script` 의 `run.sh` 를 `/scripts/run.sh` 로 마운트(실행 권한은 이미 줬습니다)해 **그 파일을 직접 실행**합니다. 그런데 Pod 가 `Error` 와 `CrashLoopBackOff` 를 오가고 `kubectl describe` 에도 별다른 이벤트가 없습니다.\n\n'
     '이유를 찾아 **가장 작게** 고치세요.\n\n'
     '- 두 Pod 가 모두 실행 중이고 Ready 여야 하며, 각 Pod 의 로그에 스크립트의 출력(`report ready on 그 Pod 이름`)이 있어야 합니다.\n'
     '- 스크립트의 기존 줄은 지우거나 바꾸지 않습니다. 이미지·마운트 방식도 그대로이고, Deployment 는 계속 이 스크립트 파일을 실행합니다.\n\n'
     '(고친 뒤 Pod 가 새로 떠서 Ready 가 될 때까지 기다린 뒤 끝내세요.)',
     '종료 코드만으로는 이유를 알 수 없습니다. 죽은 컨테이너가 마지막으로 남긴 로그 한 줄을 읽어 보세요. 파일을 프로그램처럼 부를 때 운영체제가 "누구에게 이 파일을 읽혀야 하는지" 를 어디에서 알아내는지 생각해 보면 고칠 곳이 둘 있습니다.',
     "kubectl get pods\nkubectl logs deploy/report 2>&1 | tail -3      # exec /scripts/run.sh: exec format error\n"
     "kubectl patch deploy report --type json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/command\",\"value\":[\"sh\",\"/scripts/run.sh\"]}]'\n"
     "kubectl rollout status deploy/report --timeout=120s\nkubectl logs deploy/report | head -2\n\n"
     "# 첫 줄에 인터프리터(#!/bin/sh)가 없는 파일을 직접 실행하면 커널이 어떤 프로그램에 넘길지 몰라 exec format error(종료 코드 255)가 난다. 이유는 컨테이너 로그에만 있다.\n"
     "# 고치는 길은 둘: ConfigMap 스크립트 맨 위에 #!/bin/sh 를 더하거나, 명령을 sh /scripts/run.sh 로 바꿔 셸이 파일을 읽게 한다. 어느 쪽이든 스크립트의 기존 줄은 그대로다",
     S1,
     [chk('Pod 두 개가 모두 실행 중이고 Ready 다', READY('app=report', 2, zero=False)),
      chk('각 Pod 의 로그에 스크립트의 출력이 있다', EACH('app=report', K + ' logs "$p" 2>/dev/null | grep -qx "report ready on $p"')),
      chk('스크립트의 기존 줄은 그대로다', 'b=$(' + K + " get cm report-script -o jsonpath='{.data.run\\.sh}' | sed '/^#!/d;/^[[:space:]]*$/d'); [ \"$b\" = '" + BODY1 + "' ]"),
      chk('이미지와 실행 대상 파일은 그대로다', 'c=$(' + DEP('report', '{.spec.template.spec.containers[0].command}') + '); a=$(' + DEP('report', '{.spec.template.spec.containers[0].args}') + '); i=$(' + DEP('report', '{.spec.template.spec.containers[0].image}') + '); [ -z "$a" ] && [ "$i" = busybox:1.36 ] && printf %s "$c" | grep -Eq \'^(\\["/scripts/run[.]sh"\\]|\\["(/bin/)?(sh|ash)","/scripts/run[.]sh"\\])$\'')])

# ───────────────────────── 2: ENTRYPOINT 가 있는 이미지에 args 만
NGX = 'nginx:1.27-alpine'
ARGS2 = '["-g", "daemon off; worker_rlimit_nofile 4096;"]'
S2 = CLEAN + DEPLOY('edge', 2, NGX, """      containers:
      - name: main
        image: """ + NGX + """
        args: """ + ARGS2 + """
""" + RES) + WAIT_RESTART('edge')
b.nt('nginx 에 설정 한 줄을 넘겼더니 Pod 가 뜨자마자 종료 코드 2 로 끝난다',
     'Deployment `edge`(`' + NGX + '`, Pod 2개)는 nginx 에 전역 설정 한 줄 `worker_rlimit_nofile 4096;` 을 넘기려고 `args` 를 적어 두었습니다. 그런데 Pod 가 시작하자마자 `Error` 로 끝나고 `CrashLoopBackOff` 로 바뀝니다. 컨테이너 상태의 종료 코드는 `2` 입니다.\n\n'
     '로그를 읽고 **가장 작게** 고치세요.\n\n'
     '- Pod 두 개가 Ready 이고, 실행 중인 nginx 의 마스터 프로세스가 그 설정 문자열(`daemon off; worker_rlimit_nofile 4096;`)을 받아 실행되고 있어야 합니다.\n'
     '- 이미지가 시작할 때 해 주는 준비 작업(entrypoint 스크립트)은 건너뛰지 않습니다. 이미지는 그대로입니다.',
     '로그의 맨 위 줄은 누가 어떤 인자를 받아 실패했다고 말합니다. `command` 와 `args` 가 이미지의 ENTRYPOINT·CMD 중 각각 무엇을 대신하는지, 그리고 이 이미지의 ENTRYPOINT 가 무엇인지(`docker-entrypoint.sh` 가 받는 첫 인자) 생각해 보세요.',
     "kubectl logs deploy/edge 2>&1 | head -2     # /docker-entrypoint.sh: exec: line 47: illegal option -g\n"
     "kubectl patch deploy edge --type json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/args\",\"value\":[\"nginx\",\"-g\",\"daemon off; worker_rlimit_nofile 4096;\"]}]'\n"
     "kubectl rollout status deploy/edge --timeout=120s\nkubectl logs deploy/edge | grep 'Configuration complete'\n\n"
     "# args 는 이미지의 CMD(nginx -g 'daemon off;')를 통째로 대신한다. ENTRYPOINT(/docker-entrypoint.sh)는 그대로라 첫 인자로 -g 를 받아 옵션으로 읽다가 종료 코드 2 로 끝난다.\n"
     "# 첫 단어를 nginx 로 시작하면 엔트리포인트가 준비 작업을 하고 exec 로 nginx 를 띄운다. command 로 /docker-entrypoint.sh nginx -g … 를 적어도 같은 결과다",
     S2,
     [chk('Pod 두 개가 모두 실행 중이고 Ready 다', READY('app=edge', 2, zero=False)),
      chk('nginx 마스터가 그 설정 문자열을 받아 실행 중이다', EACH('app=edge', K + ' exec "$p" -- ps -o args 2>/dev/null | grep -q "^nginx: master process .*daemon off; worker_rlimit_nofile 4096;"')),
      chk('이미지의 시작 준비 스크립트가 끝까지 돌았다', EACH('app=edge', K + ' logs "$p" 2>/dev/null | grep -q "docker-entrypoint.sh: Configuration complete"')),
      chk('이미지는 그대로다', '[ "$(' + DEP('edge', '{.spec.template.spec.containers[0].image}') + ')" = ' + NGX + ' ]')])

# ───────────────────────── 3: 줄마다 나눈 명령
S3 = CLEAN + DEPLOY('ticker', 2, 'busybox:1.36', """      containers:
      - name: main
        image: busybox:1.36
        command: ["sh", "-c"]
        args:
        - echo started
        - sleep 3600
""" + RES) + WAIT_RESTART('ticker')
b.nt('Deployment 의 Pod 가 에러 없이 Completed 로 끝났다가 다시 뜨기를 반복한다',
     'Deployment `ticker`(Pod 2개)의 컨테이너는 `started` 를 한 번 출력하고 `sleep 3600` 으로 **계속 떠 있어야** 합니다. 그런데 `kubectl get pods` 에는 `Completed` 와 `CrashLoopBackOff` 가 번갈아 보이고 RESTARTS 만 늘어납니다. 로그에는 `started` 가 있고 오류는 없습니다.\n\n'
     '고치세요.\n\n'
     '- 두 Pod 가 재시작 횟수 0 으로 실행 중이어야 하고, 각 Pod 의 로그는 `started` 한 줄입니다.\n'
     '- 컨테이너 안에서 `sleep 3600` 이 실제로 돌고 있어야 합니다. 이미지는 그대로입니다.',
     '오류가 없다는 것이 단서입니다. 컨테이너가 종료 코드 0 으로 끝났습니다. 셸에게 `-c` 뒤의 첫 문자열 하나가 "실행할 문장" 이고, 그 뒤의 문자열들은 다른 의미라는 점을 떠올려 보세요.',
     "kubectl get pod -l app=ticker -o jsonpath='{.items[0].status.containerStatuses[0].lastState.terminated.exitCode}{\"\\n\"}'   # 0\n"
     "kubectl patch deploy ticker --type json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/args\",\"value\":[\"echo started; sleep 3600\"]}]'\n"
     "kubectl rollout status deploy/ticker --timeout=120s\nkubectl logs deploy/ticker\n\n"
     "# sh -c 'echo started' 'sleep 3600' 은 첫 문자열만 실행하고 둘째는 $0(스크립트 이름 자리)이 되어 버린다. echo 가 끝나면 셸이 종료 코드 0 으로 끝난다.\n"
     "# Deployment 의 restartPolicy 는 Always 라 정상 종료도 다시 시작해 CrashLoopBackOff 로 보인다. 두 명령은 한 문자열 안에 ; 나 && 로 이어 적는다",
     S3,
     [chk('Pod 두 개가 재시작 없이 실행 중이다', READY('app=ticker', 2)),
      chk('각 Pod 의 로그는 started 한 줄이다', EACH('app=ticker', 'l=$(' + K + ' logs "$p" 2>/dev/null); [ "$l" = started ]')),
      chk('컨테이너 안에서 sleep 3600 이 돌고 있다', EACH('app=ticker', K + ' exec "$p" -- ps -o args 2>/dev/null | grep "sleep 3600" | grep -qv "#"')),
      chk('이미지는 그대로다', '[ "$(' + DEP('ticker', '{.spec.template.spec.containers[0].image}') + ')" = busybox:1.36 ]')])

# ───────────────────────── 4: 느리게 뜨는 앱과 팽팽한 liveness
APP4 = 'mkdir -p /www; n=$(( 20 + $(date +%s) % 11 )); sleep $n; cp /etc/hostname /www/index.html; exec httpd -f -p 8080 -h /www'
S4 = CLEAN + DEPLOY('ledger', 1, 'busybox:1.36', """      containers:
      - name: app
        image: busybox:1.36
        command: ["sh", "-c", \"""" + APP4 + """\"]
        ports: [{containerPort: 8080}]
""" + RES + """        livenessProbe:
          httpGet: {path: /, port: 8080}
          periodSeconds: 3
          failureThreshold: 2
        readinessProbe:
          httpGet: {path: /, port: 8080}
          periodSeconds: 3
""") + WAIT_RESTART('ledger')
import hashlib, json
APP4_JSON = json.dumps(['sh', '-c', APP4], ensure_ascii=False, separators=(',', ':'))
LP = '{.spec.template.spec.containers[0].livenessProbe.%s}'
b.nt('느리게 뜨는 앱의 Pod 가 다 뜨기도 전에 재시작을 반복한다',
     'Deployment `ledger`(Pod 1개)의 앱은 **뜨는 데 20~30초**(뜰 때마다 다릅니다) 걸리고, 뜬 뒤에는 8080 포트에서 응답합니다. 이 앱에는 livenessProbe(3초마다, 2번 실패하면 재시작)와 readinessProbe 가 있는데, 앱이 다 뜨기 전에 컨테이너가 죽어 `RESTARTS` 만 늘어납니다.\n\n'
     '고치세요. 이 과제의 핵심은 **liveness 를 팽팽하게 둔 채로**(뜬 뒤에 멈추면 15초 안에 알아채는 것을 그대로 지키며) 느린 시작을 견디게 하는 것입니다. liveness 의 시간을 늘려 버티는 방법은 쓸 수 없습니다.\n\n'
     '- 새 Pod 가 **재시작 횟수 0** 으로 Ready 가 되어야 합니다.\n'
     '- livenessProbe 의 `periodSeconds × failureThreshold` 는 15 이하, `initialDelaySeconds` 는 5 이하로 둡니다(뜨는 시간이 들쭉날쭉해서 시간 맞추기에 기대지 않습니다).\n'
     '- livenessProbe 의 점검 대상(경로·포트)과 앱의 실행 명령은 바꾸지 않습니다.\n\n'
     '(고친 뒤 새 Pod 가 Ready 가 될 때까지 기다린 뒤 끝내세요. 30초쯤 걸립니다.)',
     'liveness 의 시간을 늘리는 길은 막혀 있습니다. 컨테이너가 "아직 뜨는 중" 인 동안에만 따로 적용되고, 그것이 성공하기 전까지는 liveness 가 시작하지 않는 점검 종류를 찾아 보세요(`kubectl explain pod.spec.containers` 에서 이름에 probe 가 들어가는 필드).',
     "kubectl patch deploy ledger -p '{\"spec\":{\"template\":{\"spec\":{\"containers\":[{\"name\":\"app\",\"startupProbe\":{\"httpGet\":{\"path\":\"/\",\"port\":8080},\"periodSeconds\":5,\"failureThreshold\":12}}]}}}}'\n"
     "kubectl rollout status deploy/ledger --timeout=180s\nkubectl get pods -l app=ledger\n\n"
     "# startupProbe 가 성공할 때까지(최대 5초 × 12 = 60초) liveness·readiness 는 시작하지 않는다. 성공한 뒤에는 원래의 팽팽한 liveness(3초 × 2)가 그대로 일한다.\n"
     "# liveness 의 시간을 늘리면(initialDelaySeconds 나 failureThreshold) 뜬 뒤에 멈춘 앱도 그만큼 늦게 알아챈다",
     S4,
     [chk('새 Pod 가 재시작 없이 Ready 다', READY('app=ledger', 1)),
      chk('livenessProbe 는 15초 안에 알아챈다', 'p=$(' + DEP('ledger', LP % 'periodSeconds') + '); t=$(' + DEP('ledger', LP % 'failureThreshold') + '); d=$(' + DEP('ledger', LP % 'initialDelaySeconds') + '); [ -n "$p" ] && [ -n "$t" ] && [ $((p * t)) -le 15 ] && [ "${d:-0}" -le 5 ]'),
      chk('livenessProbe 의 점검 대상은 그대로다', '[ "$(' + DEP('ledger', LP % 'httpGet.path') + ')" = / ] && [ "$(' + DEP('ledger', LP % 'httpGet.port') + ')" = 8080 ]'),
      chk('앱의 실행 명령은 그대로다', '[ "$(' + DEP('ledger', '{.spec.template.spec.containers[0].command}') + " | md5sum | cut -d' ' -f1)\" = " + hashlib.md5(APP4_JSON.encode()).hexdigest() + ' ]')])

# ───────────────────────── 5: 너무 일찍 Ready 가 되는 readiness
APP5 = 'mkdir -p /www; sleep 25; cp /etc/hostname /www/index.html; exec httpd -f -p 8080 -h /www'
MET5 = 'mkdir -p /m; echo up > /m/index.html; exec httpd -f -p 9100 -h /m'
S5 = CLEAN + DEPLOY('gateway', 2, 'busybox:1.36', """      containers:
      - name: app
        image: busybox:1.36
        command: ["sh", "-c", \"""" + APP5 + """\"]
        ports: [{containerPort: 8080}]
""" + RES + """        readinessProbe:
          tcpSocket: {port: 9100}
          periodSeconds: 3
      - name: metrics
        image: busybox:1.36
        command: ["sh", "-c", \"""" + MET5 + """\"]
""" + RES) + """cat <<'EOF' | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: v1
kind: Service
metadata:
  name: gateway
  labels: {lab: s808}
spec:
  selector: {app: gateway}
  ports: [{port: 80, targetPort: 8080}]
EOF
kubectl rollout status deploy/gateway -n "$NS" --timeout=60s >/dev/null 2>&1
"""
APP5_JSON = json.dumps(['sh', '-c', APP5], ensure_ascii=False, separators=(',', ':'))
SEC = 'sec() { date -u -d "$(printf %s "$1" | sed "s/T/ /;s/Z//")" +%s; }; '
CAPP = '{.spec.template.spec.containers[?(@.name=="app")]'
b.nt('Pod 는 만들어지자마자 Ready 인데 새 Pod 가 뜰 때마다 한동안 연결이 거절된다',
     'Deployment `gateway`(Pod 2개)와 Service `gateway`(80 → 8080)가 있습니다. Pod 는 컨테이너가 둘입니다. `app` 은 8080 포트로 응답하는데 **뜨는 데 25초** 걸리고, `metrics` 는 보조 컨테이너로 바로 뜹니다. `app` 에 readinessProbe 가 있어 Pod 는 만들어지자마자 Ready 이고 Service 에도 바로 들어가는데, 처음 25초 동안 Service 로 호출하면 연결이 거절됩니다.\n\n'
     '`app` 이 **실제로 요청을 받을 수 있게 된 뒤에야 Pod 가 Ready** 가 되게 고치세요.\n\n'
     '- 새 Pod 두 개가 Ready 이고, 각 Pod 가 Ready 가 된 시각은 `app` 컨테이너가 시작한 지 20초 이상 뒤여야 합니다.\n'
     '- readinessProbe 는 `app` 이 응답하는 포트를 점검해야 합니다(방식은 자유). 점검을 지우거나 대기 시간만 늘리는 것은 인정하지 않습니다.\n'
     '- `app` 의 실행 명령은 바꾸지 않습니다. 고친 뒤 Service 로 호출하면 응답이 와야 합니다.\n\n'
     '(고친 뒤 새 Pod 가 Ready 가 될 때까지 기다린 뒤 끝내세요. 30초쯤 걸립니다.)',
     '두 컨테이너는 같은 Pod 의 네트워크를 함께 씁니다. 어떤 포트가 언제부터 열려 있는지는 Pod 안에서 직접 볼 수 있습니다(`kubectl exec` 로 소켓 목록을 보는 명령).',
     "kubectl exec deploy/gateway -c metrics -- netstat -ltn      # 9100 은 바로, 8080 은 25초 뒤에 열린다\n"
     "kubectl get deploy gateway -o jsonpath='{.spec.template.spec.containers[0].readinessProbe}'\n"
     "kubectl patch deploy gateway -p '{\"spec\":{\"template\":{\"spec\":{\"containers\":[{\"name\":\"app\",\"readinessProbe\":{\"tcpSocket\":{\"port\":8080}}}]}}}}'\n"
     "kubectl rollout status deploy/gateway --timeout=180s\n\n"
     "# 점검이 보조 컨테이너의 포트(9100)를 봐서 앱이 뜨기 전에 통과했다. Pod 는 같은 네트워크를 쓰므로 어느 컨테이너의 포트든 열려만 있으면 통과한다.\n"
     "# 앱 포트(8080)를 점검하면 앱이 열린 뒤에야 Ready 가 된다. httpGet 이나 wget 을 쓰는 exec 점검도 같은 결과다",
     S5,
     [chk('새 Pod 두 개가 모두 Ready 다', READY('app=gateway', 2, zero=False)),
      chk('각 Pod 는 app 이 시작하고 20초 넘게 뒤에 Ready 가 되었다', SEC + EACH('app=gateway',
          'r=$(' + K + ' get pod "$p" -o jsonpath=\'{.status.conditions[?(@.type=="Ready")].lastTransitionTime}\'); '
          's=$(' + K + ' get pod "$p" -o jsonpath=\'{.status.containerStatuses[?(@.name=="app")].state.running.startedAt}\'); '
          '[ -n "$r" ] && [ -n "$s" ] && [ $(( $(sec "$r") - $(sec "$s") )) -ge 20 ]')),
      chk('readinessProbe 가 app 의 응답 포트를 점검한다',
          't=$(' + DEP('gateway', CAPP + '.readinessProbe.tcpSocket.port}{' + CAPP[1:] + '.readinessProbe.httpGet.port}') + '); '
          'e=$(' + DEP('gateway', CAPP + '.readinessProbe.exec.command}') + '); '
          'case "$t" in 8080) true;; "") printf %s "$e" | grep -q 8080;; *) [ "$(' + K + ' get deploy gateway -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="app")].ports[?(@.name=="\'"$t"\'")].containerPort}\')" = 8080 ];; esac'),
      chk('app 의 실행 명령은 그대로다', '[ "$(' + DEP('gateway', CAPP + '.command}') + " | md5sum | cut -d' ' -f1)\" = " + hashlib.md5(APP5_JSON.encode()).hexdigest() + ' ]'),
      chk('Service 로 호출하면 Pod 가 응답한다', 'p=$(' + NAMES('app=gateway') + ' | head -n 1); all=$(' + NAMES('app=gateway') + '); [ -n "$p" ] || exit 1; ' + RETRY('( for i in 1 2 3 4; do r=$(' + K + ' exec "$p" -c metrics -- wget -qO- -T 2 http://gateway/ 2>/dev/null); printf %s "$all" | grep -qx "$r" || exit 1; done )'))])

# ───────────────────────── 6: Never 로는 영영 성공하지 못하는 Job
WARM = 'if [ -e /work/warm ]; then echo "warmup done on $(hostname)"; exit 0; fi\ntouch /work/warm\necho "cold start, retry needed"\nexit 1'
JOB6 = """apiVersion: batch/v1
kind: Job
metadata:
  name: warmup
  labels: {lab: s808}
spec:
  backoffLimit: 2
  template:
    metadata:
      labels: {lab: s808}
    spec:
      restartPolicy: Never
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sh", "/scripts/warm.sh"]
""" + RES + """        volumeMounts:
        - {name: script, mountPath: /scripts}
        - {name: work, mountPath: /work}
      volumes:
      - name: script
        configMap: {name: warm-script}
      - name: work
        emptyDir: {}
"""
S6 = CLEAN + """cat <<'EOF' | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: v1
kind: ConfigMap
metadata:
  name: warm-script
  labels: {lab: s808}
data:
  warm.sh: |
""" + ''.join('    ' + l + '\n' for l in WARM.split('\n')) + """EOF
cat > /tmp/warmup.yaml <<'EOF'
""" + JOB6 + """EOF
kubectl apply -n "$NS" -f /tmp/warmup.yaml >/dev/null
for i in $(seq 1 30); do [ "$(""" + K + """ get pods -l job-name=warmup -o name 2>/dev/null | wc -l)" -ge 1 ] && break; sleep 1; done
"""
b.nt('재시도하도록 만든 Job 이 Pod 를 새로 만들며 몇 번이나 시도하는데도 끝내 실패한다',
     'Job `warmup`(원래 정의 파일은 `/tmp/warmup.yaml`)은 캐시를 데우는 작업입니다. ConfigMap `warm-script` 의 스크립트는 **처음 실행하면 `/work` 에 흔적을 남기고 "준비 중" 이라며 실패**하고, **흔적이 이미 있으면 성공**합니다. `/work` 는 `emptyDir` 입니다. 그런데 Job 이 Pod 를 계속 새로 만들며 시도하다 결국 `Failed` 로 끝납니다.\n\n'
     '`kubectl get pods` 와 Pod 로그를 읽어 이유를 찾고, Job `warmup` 이 **성공(Complete)** 하게 만드세요. 스크립트와 볼륨 정의는 고치지 않습니다.\n\n'
     '- Job 이 성공해야 하고, 실패한 시도 때문에 `Failed` 인 Pod 가 따로 남아서는 안 됩니다(이 Job 의 Pod 는 하나).\n'
     '- Job 의 Pod 템플릿은 만든 뒤에는 바꿀 수 없습니다. 고쳐서 다시 만드세요.\n\n'
     '(Job 이 끝날 때까지 기다린 뒤 끝내세요. 20초쯤 걸립니다.)',
     '실패했을 때 "컨테이너만 다시 시작" 할지 "새 Pod 를 만들" 지는 Pod 템플릿의 한 필드가 정합니다. `emptyDir` 가 언제 만들어지고 언제 사라지는지와 함께 생각해 보세요.',
     "kubectl get pods -l job-name=warmup\nkubectl logs -l job-name=warmup --tail=2          # 모든 Pod 가 cold start 에서 끝난다\n"
     "sed 's/restartPolicy: Never/restartPolicy: OnFailure/' /tmp/warmup.yaml > /tmp/warmup2.yaml\n"
     "kubectl delete job warmup\nkubectl apply -f /tmp/warmup2.yaml\n"
     "kubectl wait --for=condition=complete job/warmup --timeout=120s\nkubectl get pods -l job-name=warmup\n\n"
     "# Never 는 실패할 때마다 새 Pod 를 만든다. emptyDir 는 Pod 와 함께 만들어지고 사라져서 매번 빈 폴더이므로 처음 실행처럼 또 실패한다.\n"
     "# OnFailure 는 같은 Pod 안에서 컨테이너만 다시 시작한다. emptyDir 가 남아 있어 두 번째 시도(약 10초 뒤)에 성공한다",
     S6,
     [chk('Job 이 성공으로 끝났다', 's=$(' + K + " get job warmup -o jsonpath='{.status.succeeded}'); f=$(" + K + " get job warmup -o jsonpath='{.status.failed}'); [ \"$s\" = 1 ] && [ -z \"$f\" -o \"$f\" = 0 ]"),
      chk('Pod 는 하나이고 스크립트가 성공 출력을 냈다', 'n=$(' + NAMES('job-name=warmup') + '); [ "$(printf %s "$n" | grep -c .)" = 1 ] && [ "$(' + K + ' get pod "$n" -o jsonpath=\'{.status.containerStatuses[0].restartCount}\')" = 1 ] && ' + K + ' logs "$n" 2>/dev/null | grep -qx "warmup done on $n"'),
      chk('Job 의 Pod 템플릿의 재시작 정책이 맞다', '[ "$(' + K + " get job warmup -o jsonpath='{.spec.template.spec.restartPolicy}')\" = OnFailure ]"),
      chk('스크립트는 고치지 않았고 Job 은 그 스크립트를 실행한다', 'b=$(' + K + " get cm warm-script -o jsonpath='{.data.warm\\.sh}'); [ \"$b\" = '" + WARM + "' ] && " + K + " get job warmup -o jsonpath='{.spec.template.spec.containers[0].command}' | grep -q /scripts/warm.sh")])

# ───────────────────────── 7: 프로브 포트 이름
S7 = CLEAN + DEPLOY('portal', 2, NGX, """      containers:
      - name: main
        image: """ + NGX + """
        ports: [{name: web, containerPort: 80}]
""" + RES + """        livenessProbe:
          httpGet: {path: /, port: http}
          periodSeconds: 3
          failureThreshold: 2
        readinessProbe:
          httpGet: {path: /, port: http}
          periodSeconds: 3
""") + """cat <<'EOF' | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: v1
kind: Service
metadata:
  name: portal
  labels: {lab: s808}
spec:
  selector: {app: portal}
  ports: [{port: 80, targetPort: http}]
EOF
for i in $(seq 1 40); do [ "$(""" + K + """ get events --field-selector reason=Unhealthy -o name 2>/dev/null | wc -l)" -ge 1 ] && break; sleep 1; done
"""
PROBE_OK = ('for k in livenessProbe readinessProbe; do '
            'q=$(' + K + ' get deploy portal -o jsonpath="{.spec.template.spec.containers[0].$k.httpGet.port}"); '
            'n=$(' + K + ' get deploy portal -o jsonpath="{range .spec.template.spec.containers[0].ports[*]}{.name} {end}"); '
            '[ -n "$q" ] || exit 1; case "$q" in 80) ;; *) printf " %s" "$n" | grep -q " $q " || exit 1;; esac; done')
b.nt('Pod 는 Running 인데 READY 가 0/1 에서 오르지 않고 재시작도 없다',
     'Deployment `portal`(`' + NGX + '`, Pod 2개)과 Service `portal`(80)이 있습니다. Pod 는 `Running` 인데 READY 가 `0/1` 이고, 한참 지나도 RESTARTS 는 0 입니다. 로그에는 문제가 없습니다. `kubectl describe pod` 의 이벤트를 읽고 고치세요.\n\n'
     '- 두 Pod 가 재시작 없이 Ready 이고, Service 에 준비된 엔드포인트가 2개여야 합니다.\n'
     '- Service 이름으로 호출하면 nginx 가 응답해야 합니다.\n'
     '- livenessProbe 와 readinessProbe 는 둘 다 남아 있고, 둘 다 실제 존재하는 포트를 가리켜야 합니다(지우지 않습니다).\n\n'
     '(고친 뒤 새 Pod 가 Ready 가 될 때까지 기다린 뒤 끝내세요.)',
     '이벤트의 메시지에 점검이 포트를 어떻게 읽으려다 실패했는지 적혀 있습니다. 그 이름이 Pod 안에서 어디에 정의되어 있는지, 그리고 같은 이름을 보는 다른 오브젝트가 또 있는지 살펴보세요.',
     "kubectl describe pod -l app=portal | grep -A1 Unhealthy      # probe errored … parsing \"http\"\n"
     "kubectl get deploy portal -o jsonpath='{.spec.template.spec.containers[0].ports}'\nkubectl get svc portal -o jsonpath='{.spec.ports}'\n"
     "kubectl patch deploy portal --type json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/ports/0/name\",\"value\":\"http\"}]'\n"
     "kubectl rollout status deploy/portal --timeout=120s\nkubectl get endpointslices -l kubernetes.io/service-name=portal\n\n"
     "# 프로브의 port 가 이름이면 컨테이너의 ports 에서 그 이름을 찾는다. 못 찾으면 점검은 실패가 아니라 오류(unknown state)가 되어 readiness 는 통과하지 못하고,\n"
     "# liveness 는 오류라서 죽이지도 않는다(그래서 재시작이 없다). Service 의 이름 있는 targetPort 도 같은 이름을 보므로, 컨테이너 포트 이름을 http 로 바꾸면 셋이 한 번에 맞는다.\n"
     "# 프로브와 targetPort 를 숫자 80 이나 web 으로 바꿔도 같은 상태가 된다",
     S7,
     [chk('Pod 두 개가 재시작 없이 Ready 다', READY('app=portal', 2)),
      chk('Service 에 준비된 엔드포인트가 두 개다', '[ "$(' + K + ' get endpointslices -l kubernetes.io/service-name=portal -o go-template=\'{{range .items}}{{range .endpoints}}{{if .conditions.ready}}x{{end}}{{end}}{{end}}\' | wc -c | tr -d " ")" = 2 ]'),
      chk('Service 이름으로 호출하면 nginx 가 응답한다', 'p=$(' + NAMES('app=portal') + ' | head -n 1); [ -n "$p" ] || exit 1; ' + RETRY(K + ' exec "$p" -- wget -qO- -T 2 http://portal/ 2>/dev/null | grep -q "Welcome to nginx"')),
      chk('두 점검이 남아 있고 존재하는 포트를 가리킨다', PROBE_OK)])

# ───────────────────────── 8: 객관식·빈칸·순서
b.choice('livenessProbe 의 포트 이름이 틀렸는데 앱이 멈춘다면',
         'Pod 의 컨테이너 포트 이름은 `web` 인데 livenessProbe 의 `httpGet.port` 에 `http` 라고 적었습니다(readinessProbe 는 맞습니다). 앱이 완전히 멈춰 응답하지 않게 되면 kubelet 은 이 컨테이너를 어떻게 할까요?',
         '점검이 "실패" 한 것과 "점검 자체를 하지 못한" 것은 다르게 다뤄집니다. 이벤트 메시지에 어떤 말이 나오는지 떠올려 보세요.',
         ['점검이 오류(unknown)로 끝나 실패로 세어지지 않으므로 재시작하지 않는다', '점검이 실패로 세어져 실패 횟수가 임계값만큼 쌓이면 kubelet 이 컨테이너를 재시작한다', '포트 이름을 못 찾으면 컨테이너 포트 목록의 첫 번째 포트로 대신 점검해서 통과한다', '이름이 맞지 않는 Pod 는 만들 때 API 서버가 검증에서 거부하므로 처음부터 생기지 않는다'], 0,
         '이름을 포트 번호로 바꾸지 못하면 점검은 실패가 아니라 `errored and resulted in unknown state` 라는 오류로 끝납니다. readiness 는 통과하지 못해 Ready 가 오르지 않지만, liveness 는 오류를 실패로 세지 않아 컨테이너를 죽이지 않습니다. 이 클러스터에서 liveness 가 7분 넘게 오류를 낸 Pod 도 재시작 0 이었습니다. 이름은 API 서버가 검사하지 않아 Pod 는 그대로 만들어지므로, 앱이 멈춰도 아무도 알아채지 못합니다.')
b.fill('스크립트를 직접 실행하려면 맨 위에',
       '컨테이너의 `command` 로 ConfigMap 의 스크립트 파일을 직접 실행합니다(실행 권한은 있습니다). 로그에 `exec format error` 가 나지 않도록, 스크립트의 **맨 첫 줄**을 채우세요.',
       '첫 두 글자와 인터프리터의 위치를 생각해 보세요. 위치는 절대 경로로 씁니다.',
       '{0}\necho "report ready on $(hostname)"\nexec sleep 7200', ['#!/bin/sh', '#!sh', '#/bin/sh', '!#/bin/sh', '//bin/sh'], [0],
       '파일을 직접 실행하면 커널은 첫 두 글자 `#!` 뒤의 절대 경로를 인터프리터로 삼아 그 파일을 넘깁니다. 첫 줄이 없으면 어떤 프로그램에 넘길지 몰라 `exec format error` 가 되고, 이 이미지에서는 종료 코드 255 와 로그 한 줄만 남습니다. `#!sh` 처럼 상대 경로를 쓰면 찾지 못하고, `#/bin/sh` 는 그냥 주석이며 `!#` 나 `//` 는 인터프리터 지정이 아닙니다.')
b.order('nginx 이미지가 시작할 때 일어나는 일',
        'nginx 이미지의 시작 스크립트(`/docker-entrypoint.sh`)가 `nginx -g "daemon off;"` 를 인자로 받아 실행될 때, 안에서 일어나는 일을 시간 순서대로 놓으세요. 서버로 바뀐 뒤에는 스크립트가 할 일이 남아 있지 않고, 준비 작업을 할지는 받은 인자를 본 뒤에 정하며, 인자를 보려면 스크립트가 먼저 실행되어야 합니다.',
        '컨테이너 로그에서 `docker-entrypoint.sh` 가 남긴 줄들이 무엇을 하는 줄인지 읽어 보세요.',
        ['준비 스크립트들을 차례로 돌리고 `Configuration complete; ready for start up` 을 출력한다', '`exec` 로 자기 자신을 받은 인자(`nginx -g …`)로 바꿔 nginx 가 PID 1 이 된다', '컨테이너 런타임이 `/docker-entrypoint.sh` 를 인자와 함께 실행한다', '첫 번째 인자가 `nginx` 인지 확인해 준비 작업을 할지 정한다'], [2, 3, 0, 1],
        '런타임이 ENTRYPOINT 스크립트를 실행하면(첫째) 스크립트는 첫 인자가 `nginx` 인지 봅니다(둘째). 맞으면 `/docker-entrypoint.d/` 의 준비 스크립트를 돌리고 `Configuration complete; ready for start up` 을 출력합니다(셋째). 마지막에 `exec "$@"` 로 자신을 nginx 로 바꿉니다(넷째). 이 클러스터에서 확인한 대로 `ps` 의 마스터 프로세스는 `nginx -g daemon off; …` 로 보입니다. 첫 인자가 `-g` 이면 둘째에서 준비 작업을 건너뛰고 곧바로 `exec -g …` 가 되어 `illegal option -g`(종료 코드 2)로 끝납니다.')

if __name__ == '__main__':
    preview(b)
