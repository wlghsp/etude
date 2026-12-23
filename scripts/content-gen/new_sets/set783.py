import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
import hashlib
# 세트 783: 무중단 롤아웃과 정상 종료 — 요청이 실제로 깨지는지 재서 판단한다 (단원 61, Pod 수명주기·보안·네트워크 정책).
# 앞 세트(같은 단원): 670(SIGTERM 못 받는 PID 1 = sleep 에 trap), 701(지우는 Pod 의 엔드포인트 상태 읽기), 720(느린 exec 점검),
#   26(preStop·terminationGracePeriodSeconds 를 "설정하기"), 492(--now), 487/654(startupProbe·성급한 liveness: 겹쳐서 뺐다), 227/339/493/735(Ready 가 아닌 Pod 고치기),
#   683(퍼센트 롤링이 막힌 때), 730(업데이트만 하면 멈춤), 763(PDB), 220/151/294/313(유예 시간 선택·채우기·순서).
# 새 점: 위 세트는 모두 "설정이 있다/Pod 가 Ready 다"를 본다. 여기서는 Service 를 계속 부르는 loadgen Pod 가 남긴 로그에서 "롤아웃 한 번 동안 실패한 요청 수"를 직접 재어 채점한다.
#   ① 앱이 뜨기 전에 Ready 로 취급되는 새 Pod 에 가는 요청(readinessProbe 없음)  ② 이미 readiness 는 있으나 maxUnavailable 100% 로 열린 틈
#   ③ 옛 Pod 가 종료 신호를 받자마자 연결을 닫는데 엔드포인트에서 빠지는 데 걸리는 시간(preStop)  ④ preStop 이 먹는 유예 시간 때문에 처리 중이던 긴 요청이 SIGKILL 에 끊김
#   ⑤ 시작 스크립트의 마지막 줄이 exec 가 아니라 셸이 PID 1 로 남아 nginx 가 종료 신호(이 클러스터에서는 이미지의 STOPSIGNAL 인 SIGQUIT)를 못 받음
#   ⑤ 는 670 과 같은 "PID 1 의 신호" 계열이지만, 670 은 sleep 에 trap 을 걸어 직접 처리하는 문제이고 여기서는 실제 서버(nginx)를 감싼 스크립트에서 exec 로 신호가 앱에 닿게 하고
#   앱이 신호를 처리했다는 로그(received, shutting down)와 Pod 가 사라지는 시간으로 채점한다.
# 측정값(로컬 k3d, 부하 Pod 가 0.2초 간격 2개 일꾼): ① 새 Pod 가 뜨는 4초 동안 실패 9~16건 ③ preStop 없음 3~6건, preStop sleep 5 이면 0건(sleep 1 은 0~2건) ④ 유예 8초에 25초짜리 다운로드는 일꾼 30개 전부 끊김, 20초도 끊김, 40초 이상은 0건.
# 주의(측정으로 알게 된 것): 고치기 전 Pod 는 내려갈 때 연결 거부가 몇 초 이어지므로, 고친 설정을 확인하는 롤아웃은 앞 롤아웃의 옛 Pod 가 사라지고 몇 초 지난 뒤에 해야 한다(채점은 가장 최근 롤아웃 시각부터의 로그만 센다). 긴 요청 일꾼은 시작 시각과 간격을 흩뜨려야 박자가 맞춰져 한 번 더 롤아웃해도 실패가 0건이 되는 일이 없다.
# 학습자 셸의 기본 네임스페이스는 세션 네임스페이스($NS). 체크는 -n "$NS" 를 붙인다. 이미지 받기는 setup 이 기다리지 않는다(Ready 대기만).
# ephemeral container 는 쓰지 않는다. loadgen 은 PID 1 을 `exec sleep` 으로 둔다(백그라운드 루프가 끝나도 컨테이너가 같이 끝나지 않게).

LAB = 'lab=l783'
CLEAN = ('kubectl delete deploy,svc,cm -n "$NS" -l ' + LAB + ' --ignore-not-found --wait=false >/dev/null 2>&1; '
         'kubectl delete pod -n "$NS" -l ' + LAB + ' --grace-period=1 --ignore-not-found --wait=false >/dev/null 2>&1; '
         'i=0; while [ $i -lt 25 ] && kubectl get pod -n "$NS" -l ' + LAB + ' --no-headers 2>/dev/null | grep -q .; do sleep 1; i=$((i+1)); done')

RES = '        resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 100m, memory: 64Mi}}\n'


def lg_script(svc, path='', timeout=2, workers=2, pause='0.2', spread=False):
    """loadgen 컨테이너가 도는 스크립트. Service 가 처음 답할 때까지 기다린 뒤 `시각 ok|fail` 줄을 남긴다.
    spread: 일꾼들이 같은 순간에 한꺼번에 실패해 박자가 맞춰지지 않도록 시작 시각과 간격을 흩뜨린다(긴 요청용)."""
    head = f'until wget -q -T 2 -O /dev/null http://{svc}/ 2>/dev/null; do sleep 1; done\n'
    req = f'wget -q -T {timeout} -O /dev/null http://{svc}/{path} 2>/dev/null'
    if spread:
        return (head + f'w() {{ sleep $(($1 % 25)); while true; do if {req}; then echo "$(date +%s) ok"; else echo "$(date +%s) fail"; fi; sleep 0.$((($(date +%s) + $1) % 10)); done; }}\n'
                f'i=0; while [ $i -lt {workers} ]; do w $i & i=$((i+1)); done\nexec sleep 86400\n')
    return (head + f'w() {{ while true; do if {req}; then echo "$(date +%s) ok"; else echo "$(date +%s) fail"; fi; sleep {pause}; done; }}\n'
            + ' '.join(['w &'] * workers) + '\nexec sleep 86400\n')


def lg_yaml(script, mem='32Mi'):
    body = ''.join('      ' + ln + '\n' for ln in script.rstrip('\n').split('\n'))
    return ('apiVersion: v1\nkind: Pod\nmetadata:\n  name: loadgen\n  labels: {lab: l783}\nspec:\n  terminationGracePeriodSeconds: 1\n  containers:\n  - name: c\n'
            '    image: busybox:1.36\n    command: ["sh","-c"]\n    args:\n    - |\n' + body +
            '    resources: {requests: {cpu: 10m, memory: 8Mi}, limits: {cpu: 50m, memory: ' + mem + '}}\n')


def md5(s): return hashlib.md5(s.encode()).hexdigest()


def deploy_yaml(name, replicas, args, readiness, extra_spec='', lifecycle='', strategy=''):
    a = ''.join('          ' + ln + '\n' for ln in args.rstrip('\n').split('\n'))
    return (f'apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: {name}\n  labels: {{lab: l783}}\nspec:\n  replicas: {replicas}\n{strategy}'
            f'  selector: {{matchLabels: {{app: {name}}}}}\n  template:\n    metadata:\n      labels: {{app: {name}, lab: l783}}\n    spec:\n{extra_spec}'
            '      containers:\n      - name: web\n        image: nginx:1.27-alpine\n'
            + (f'        command: ["sh","-c"]\n        args:\n        - |\n{a}' if args else '') + readiness + lifecycle + RES +
            f'---\napiVersion: v1\nkind: Service\nmetadata:\n  name: {name}\n  labels: {{lab: l783}}\nspec:\n  selector: {{app: {name}}}\n  ports: [{{port: 80}}]\n')


PROBE = '        readinessProbe: {httpGet: {path: /, port: 80}, periodSeconds: 1}\n'
PRESTOP5 = '        lifecycle: {preStop: {exec: {command: ["sleep","5"]}}}\n'


def setup(name, yaml, lg, wait_ok=True):
    s = (CLEAN + '\ncat <<\'EOF\' | kubectl apply -n "$NS" -f - >/dev/null\n' + yaml + 'EOF\n'
         f'kubectl rollout status deploy/{name} -n "$NS" --timeout=120s >/dev/null\n'
         'sleep 2\ncat <<\'EOF\' | kubectl apply -n "$NS" -f - >/dev/null\n' + lg + 'EOF\n'
         'kubectl wait --for=condition=Ready pod/loadgen -n "$NS" --timeout=120s >/dev/null\n')
    if wait_ok:
        s += 'i=0; while [ $i -lt 30 ] && ! kubectl logs loadgen -n "$NS" 2>/dev/null | grep -q " ok"; do sleep 1; i=$((i+1)); done\n'
    return s + 'true'


# ---------- 공통 채점 조각 ----------
def rsj(app):  # 가장 최근에 만들어진 ReplicaSet 의 "이름 시각"
    return (f'kubectl get rs -n "$NS" -l app={app} --sort-by=.metadata.creationTimestamp '
            "-o jsonpath='{.items[-1:].metadata.name} {.items[-1:].metadata.creationTimestamp}' 2>/dev/null")


EPOCH = 'date -u -D "%Y-%m-%dT%H:%M:%SZ" -d "$1" +%s'


def c_all_new(app):
    return ('set -- $(' + rsj(app) + '); rs=$1; [ -n "$rs" ] || exit 1; '
            f'want=$(kubectl get deploy {app} -n "$NS" -o jsonpath=\'{{.spec.replicas}}\' 2>/dev/null); [ -n "$want" ] && [ "$want" -ge 1 ] || exit 1; '
            f'[ "$(kubectl get pods -n "$NS" -l app={app} --no-headers 2>/dev/null | wc -l)" = "$want" ] && '
            f'[ "$(kubectl get pods -n "$NS" -l app={app} -o jsonpath=\'{{range .items[*]}}{{.metadata.ownerReferences[0].name}} {{.metadata.deletionTimestamp}}{{"\\n"}}{{end}}\' 2>/dev/null | grep -c "^$rs $")" = "$want" ] && '
            f'[ "$(kubectl get deploy {app} -n "$NS" -o jsonpath=\'{{.status.readyReplicas}}\' 2>/dev/null)" = "$want" ]')


def c_loadgen(app, script):
    return ('set -- $(' + rsj(app) + '); [ -n "$2" ] || exit 1; T=$(date -u -D "%Y-%m-%dT%H:%M:%SZ" -d "$2" +%s); '
            'lc=$(kubectl get pod loadgen -n "$NS" -o jsonpath=\'{.metadata.creationTimestamp}\' 2>/dev/null); [ -n "$lc" ] || exit 1; '
            'L=$(date -u -D "%Y-%m-%dT%H:%M:%SZ" -d "$lc" +%s); [ "$L" -lt "$T" ] && '
            '[ "$(kubectl get pod loadgen -n "$NS" -o jsonpath=\'{.status.phase} {.status.containerStatuses[0].restartCount}\' 2>/dev/null)" = "Running 0" ] && '
            '[ "$(kubectl get pod loadgen -n "$NS" -o jsonpath=\'{.spec.containers[0].args[0]}\' 2>/dev/null | md5sum | awk \'{print $1}\')" = ' + md5(script if script.endswith('\n') else script + '\n') + ' ]')


def c_nofail(app, min_ok, max_fail=0):
    return ('set -- $(' + rsj(app) + '); [ -n "$2" ] || exit 1; T=$(date -u -D "%Y-%m-%dT%H:%M:%SZ" -d "$2" +%s); '
            'kubectl logs loadgen -n "$NS" 2>/dev/null | awk -v t=$T \'$1>=t{c[$2]++} END{exit !(c["ok"]>=' + str(min_ok) + ' && c["fail"]+0<=' + str(max_fail) + ')}\'')


def c_args(app, text):
    return (f'[ "$(kubectl get deploy {app} -n "$NS" -o jsonpath=\'{{.spec.template.spec.containers[0].args[0]}}\' 2>/dev/null | md5sum | awk \'{{print $1}}\')" = '
            + md5(text if text.endswith('\n') else text + '\n') + ' ]')


C_ALL = '가장 최근 롤아웃의 Pod 만 남아 모두 준비됐다 (이전 Pod 는 완전히 사라졌다)'
C_LG = 'loadgen 은 그 롤아웃이 시작되기 전부터 그대로 돌고 있다'

# ---------- 1. 새 Pod 가 뜨기 전에 트래픽 (readinessProbe 없음) ----------
ARGS1 = "echo \"$HOSTNAME\" > /usr/share/nginx/html/index.html\necho warming up\nsleep 4\nexec nginx -g 'daemon off;'\n"
LG1 = lg_script('shop')
Y1 = deploy_yaml('shop', 2, ARGS1, '', lifecycle=PRESTOP5)
S1 = setup('shop', Y1, lg_yaml(LG1))

b = SetBuilder(783, '무중단 롤아웃과 정상 종료: 롤아웃 한 번 동안 실패한 요청을 직접 재고, 새 Pod 와 내려가는 Pod 사이의 틈 메우기',
               'Pod 가 Ready 라고 해서 배포가 무중단인 것은 아닙니다. Service 를 쉬지 않고 부르는 loadgen Pod 의 로그로 롤아웃 한 번 동안 실패한 요청 수를 직접 세 보고, '
               '앱이 뜨기 전에 트래픽을 받는 새 Pod, 한꺼번에 내려가는 옛 Pod 가 만드는 공백, 종료 신호를 받자마자 연결을 닫는 앱, 유예 시간에 끊기는 긴 요청, '
               '신호가 앱에 닿지 못하는 시작 스크립트를 하나씩 고칩니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 61, 90, '🚦',
               [{"title": "Pod 의 종료", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination"},
                {"title": "컨테이너 수명주기 훅", "url": "https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/"},
                {"title": "Deployment 의 롤링 업데이트", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-update-deployment"},
                {"title": "프로브 설정", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/"}], 783)

b.nt('롤아웃할 때마다 요청 일부가 실패한다',
     'Deployment `shop`(Pod 2개)과 Service `shop` 이 있고, Pod `loadgen` 이 Service 를 0.2초마다 불러 결과를 `시각 ok` 또는 `시각 fail` 한 줄씩 로그에 남깁니다. (`kubectl logs loadgen`)\n\n'
     'Pod 에는 종료 전 지연(preStop)이 이미 들어 있습니다. 새 버전을 올릴 때마다 요청 일부가 실패한다는 제보가 있습니다. `kubectl rollout restart deployment/shop` 으로 재현해 로그를 확인하고, **롤아웃 한 번 동안 실패한 요청이 하나도 없도록** `shop` 을 고치세요.\n\n'
     '앱의 시작 명령(웜업 포함)은 그대로 둡니다. 채점은 **가장 최근 롤아웃**을 봅니다: 옛 Pod 가 모두 사라진 뒤, 그 롤아웃이 시작된 시각부터의 loadgen 로그에 `fail` 이 없어야 합니다. loadgen 은 건드리지 마세요(지우거나 다시 만들면 안 됩니다).',
     '실패하는 시각을 롤아웃 시각과 맞춰 보고, 새 Pod 가 Service 의 엔드포인트에 들어가는 시점이 앱이 요청을 받을 수 있는 시점과 같은지 생각해 보세요. 그 시점을 정하는 것이 무엇인지 살펴보세요.',
     "kubectl logs loadgen -n $NS | grep -c fail\nkubectl get deploy shop -n $NS -o yaml | grep -n -A6 containers:\nkubectl patch deploy shop -n $NS --type json -p '[{\"op\":\"add\",\"path\":\"/spec/template/spec/containers/0/readinessProbe\",\"value\":{\"httpGet\":{\"path\":\"/\",\"port\":80},\"periodSeconds\":1}}]'\nkubectl rollout status deploy/shop -n $NS --timeout=120s\ni=0; while [ $i -lt 30 ] && [ \"$(kubectl get pods -n $NS -l app=shop --no-headers | wc -l)\" != 2 ]; do sleep 1; i=$((i+1)); done\nkubectl logs loadgen -n $NS | tail -5\n\n# readinessProbe 가 없으면 컨테이너가 시작되는 즉시 Ready 라서 아직 포트를 열지 않은 새 Pod 가 엔드포인트에 들어간다. 프로브를 달면 nginx 가 응답하기 시작한 뒤에야 Ready 가 되고, 옛 Pod 는 새 Pod 가 Ready 가 된 다음에 내려간다. 프로브를 달아 시작된 롤아웃 자체가 이미 가장 최근 롤아웃이므로 한 번 더 할 필요는 없다",
     S1, [chk(C_ALL, c_all_new('shop')),
          chk('앱의 시작 명령과 이미지는 그대로다', c_args('shop', ARGS1) + ' && [ "$(kubectl get deploy shop -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].image}\' 2>/dev/null)" = nginx:1.27-alpine ]'),
          chk(C_LG, c_loadgen('shop', LG1)),
          chk('그 롤아웃 동안 요청을 충분히 보냈고 실패는 하나도 없다', c_nofail('shop', 20))])

# ---------- 2. readiness 는 있는데 maxUnavailable 100% ----------
ARGS2 = ARGS1
LG2 = lg_script('api')
Y2 = deploy_yaml('api', 2, ARGS2, PROBE, lifecycle=PRESTOP5,
                 strategy='  strategy:\n    type: RollingUpdate\n    rollingUpdate: {maxSurge: 0, maxUnavailable: "100%"}\n')
S2 = setup('api', Y2, lg_yaml(LG2))
b.nt('준비 점검도 종료 지연도 있는데 롤아웃 중에 한동안 모든 요청이 실패한다',
     'Deployment `api`(Pod 2개)와 Service `api`, 그리고 `api` 를 0.2초마다 부르는 Pod `loadgen`(로그: `시각 ok|fail`)이 있습니다. Pod 에는 준비 점검과 종료 전 지연이 이미 들어 있습니다.\n\n'
     '그런데 `kubectl rollout restart deployment/api` 를 하면 몇 초 동안 요청이 전부 실패합니다. **롤아웃 한 번 동안 실패한 요청이 하나도 없도록** 고치세요. 앱의 시작 명령과 이미지는 그대로 둡니다.\n\n'
     '채점은 **가장 최근 롤아웃**을 봅니다. 고친 설정으로 시작된 롤아웃이 있어야 하고(고친 설정으로 롤아웃이 새로 시작된 상태여야 합니다), 옛 Pod 가 모두 사라진 뒤 그 롤아웃 시각 이후의 loadgen 로그에 `fail` 이 없어야 합니다. loadgen 은 건드리지 마세요.',
     '롤아웃 중에 Pod 가 몇 개까지 한꺼번에 내려갈 수 있는지, 새 Pod 가 몇 개까지 더 뜰 수 있는지는 Deployment 의 어떤 필드가 정합니까? 지금 값을 읽어 보세요.',
     "kubectl logs loadgen -n $NS | grep -c fail\nkubectl get deploy api -n $NS -o jsonpath='{.spec.strategy}'; echo\nkubectl patch deploy api -n $NS -p '{\"spec\":{\"strategy\":{\"rollingUpdate\":{\"maxSurge\":1,\"maxUnavailable\":0}}}}'\nkubectl rollout restart deploy/api -n $NS\nkubectl rollout status deploy/api -n $NS --timeout=120s\ni=0; while [ $i -lt 30 ] && [ \"$(kubectl get pods -n $NS -l app=api --no-headers | wc -l)\" != 2 ]; do sleep 1; i=$((i+1)); done\nkubectl logs loadgen -n $NS | tail -3\n\n# maxUnavailable 100% 에 maxSurge 0 이면 옛 Pod 둘이 한꺼번에 내려가고 그제야 새 Pod 가 만들어져, 새 Pod 가 Ready 가 될 때까지 엔드포인트가 비어 있다. maxUnavailable 0(또는 50%)이면 옛 Pod 가 새 Pod 가 Ready 가 된 뒤에 내려가 항상 받아 주는 Pod 가 있다. strategy 만 바꾸면 Pod 템플릿이 그대로라 롤아웃이 저절로 시작되지 않으므로 rollout restart 로 새 전략의 롤아웃을 일으킨다",
     S2, [chk(C_ALL, c_all_new('api')),
          chk('앱의 시작 명령과 이미지는 그대로다', c_args('api', ARGS2) + ' && [ "$(kubectl get deploy api -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].image}\' 2>/dev/null)" = nginx:1.27-alpine ]'),
          chk(C_LG, c_loadgen('api', LG2)),
          chk('그 롤아웃 동안 요청을 충분히 보냈고 실패는 하나도 없다', c_nofail('api', 20))])

# ---------- 3. 종료 신호 직후 연결을 닫는 앱 (preStop) ----------
LG3 = lg_script('cart', workers=5, pause='0.1')
Y3 = deploy_yaml('cart', 2, '', PROBE)
S3 = setup('cart', Y3, lg_yaml(LG3))
b.nt('롤아웃 때마다 연결이 거부되는 요청이 몇 건씩 난다',
     'Deployment `cart`(nginx, Pod 2개, 준비 점검 있음)와 Service `cart`, 그리고 `cart` 를 쉬지 않고 부르는 Pod `loadgen`(로그: `시각 ok|fail`)이 있습니다.\n\n'
     '새 Pod 는 멀쩡히 뜨는데도 `kubectl rollout restart deployment/cart` 를 할 때마다 요청 몇 건이 실패합니다. 앱도 이미지도 그대로 두고 **Deployment 설정만 고쳐서** 롤아웃 한 번 동안 실패한 요청이 하나도 없게 하세요.\n\n'
     '고쳤다면 그 롤아웃이 끝나고 **옛 Pod 가 모두 사라진 뒤 몇 초 더 기다렸다가 롤아웃을 한 번 더 일으켜**, 고친 설정을 가진 Pod 가 내려가는 장면까지 확인하세요. 채점은 **가장 최근 롤아웃**을 봅니다: 옛 Pod 가 모두 사라진 뒤, 그 롤아웃 시각부터의 loadgen 로그에 `fail` 이 없는 것이 목표입니다. 다만 서버가 바쁠 때 생기는 한두 건의 오차를 감안해 **3건 이하**면 통과로 봅니다. 고친 값이 너무 작으면 운에 따라 갈리니 여유를 두세요. loadgen 은 건드리지 마세요.',
     '로그의 fail 이 몰리는 시각을 보세요. Pod 가 지워지기 시작하는 것과 Service 가 그 Pod 로 요청을 보내지 않게 되는 것이 정말 같은 순간일까요?',
     "kubectl logs loadgen -n $NS | grep -c fail\nkubectl patch deploy cart -n $NS -p '{\"spec\":{\"template\":{\"spec\":{\"containers\":[{\"name\":\"web\",\"lifecycle\":{\"preStop\":{\"exec\":{\"command\":[\"sleep\",\"5\"]}}}}]}}}}'\nkubectl rollout status deploy/cart -n $NS --timeout=120s\ni=0; while [ $i -lt 40 ] && [ \"$(kubectl get pods -n $NS -l app=cart --no-headers | wc -l)\" != 2 ]; do sleep 1; i=$((i+1)); done\nsleep 5\nkubectl rollout restart deploy/cart -n $NS\nkubectl rollout status deploy/cart -n $NS --timeout=120s\ni=0; while [ $i -lt 40 ] && [ \"$(kubectl get pods -n $NS -l app=cart --no-headers | wc -l)\" != 2 ]; do sleep 1; i=$((i+1)); done\nkubectl logs loadgen -n $NS | tail -3\n\n# Pod 삭제와 동시에 컨테이너가 종료 신호를 받고 nginx 는 바로 리스닝을 닫지만, 엔드포인트가 바뀌어 kube-proxy 규칙에 반영되기까지는 잠깐 걸린다. 그 사이 온 요청이 거부된다. preStop 에서 몇 초 쉬면 그동안 nginx 가 계속 받아 준다(sleep 뒤에 신호가 간다). 고친 설정이 처음 롤아웃될 때는 옛 Pod 가 preStop 이 없는 채로 내려가므로 한 번 더 롤아웃해야 확인된다",
     S3, [chk(C_ALL, c_all_new('cart')),
          chk('이미지는 그대로다', '[ "$(kubectl get deploy cart -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].image}\' 2>/dev/null)" = nginx:1.27-alpine ]'),
          chk(C_LG, c_loadgen('cart', LG3)),
          chk('그 롤아웃 동안 요청을 충분히 보냈고 실패는 거의 없다', c_nofail('cart', 40, 3))])

# ---------- 4. 처리 중이던 긴 요청이 유예 시간에 끊김 ----------
ARGS4 = ("head -c 1000 /dev/zero | tr '\\0' x > /usr/share/nginx/html/big\n"
         "printf 'server {\\n listen 80;\\n root /usr/share/nginx/html;\\n location /big { limit_rate 40; }\\n}\\n' > /etc/nginx/conf.d/default.conf\n"
         "exec nginx -g 'daemon off;'\n")
LG4 = lg_script('media', path='big', timeout=40, workers=30, spread=True)
Y4 = deploy_yaml('media', 2, ARGS4, PROBE, extra_spec='      terminationGracePeriodSeconds: 8\n', lifecycle=PRESTOP5)
S4 = setup('media', Y4, lg_yaml(LG4, '96Mi'), wait_ok=False)
b.nt('롤아웃 때 25초 걸리는 다운로드가 중간에 끊긴다',
     'Deployment `media`(nginx, Pod 2개)는 `/big` 을 천천히(한 번에 약 25초) 내려 주고, Pod `loadgen` 이 30개씩 동시에 `/big` 을 계속 받으며 끝날 때마다 `시각 ok` 또는 `시각 fail` 을 로그에 남깁니다. (한 줄이 나오기까지 25초쯤 걸립니다. 로그가 아직 비어 있으면 잠시 기다리세요)\n\n'
     'Pod 에는 종료 전 지연(preStop)이 이미 있고 nginx 는 종료 신호를 받으면 처리 중인 요청을 마치고 끝나는 방식입니다. 그런데 롤아웃 때마다 받던 다운로드 일부가 끊깁니다. 앱·이미지·preStop 은 그대로 두고 **Deployment 의 시간 설정만 고쳐서** 롤아웃 한 번 동안 실패한 다운로드가 하나도 없게 하세요.\n\n'
     '채점은 **가장 최근 롤아웃**을 봅니다. 고친 설정을 가진 Pod 가 내려가는 것까지 보려면, 첫 롤아웃의 옛 Pod 가 모두 사라지고 몇 초 지난 뒤에 롤아웃을 한 번 더 일으키세요. 옛 Pod 가 모두 사라진 뒤, 그 롤아웃 시각부터의 loadgen 로그에 `fail` 이 없어야 합니다. Deployment 의 종료 관련 시간 값은 합쳐서 150초를 넘기지 마세요. 경계값에 맞추면 부하에 따라 갈리니 여유를 두세요.',
     '끊기는 시각이 Pod 가 지워진 뒤 몇 초쯤인지 세어 보고, 그 사이에 쓰이는 시간이 무엇무엇인지 더해 보세요. 한 항목이 다른 항목의 시간을 나눠 쓰고 있을 수 있습니다.',
     "kubectl logs loadgen -n $NS | grep -c fail\nkubectl get deploy media -n $NS -o jsonpath='{.spec.template.spec.terminationGracePeriodSeconds} {.spec.template.spec.containers[0].lifecycle}'; echo\nkubectl patch deploy media -n $NS -p '{\"spec\":{\"template\":{\"spec\":{\"terminationGracePeriodSeconds\":60}}}}'\nkubectl rollout status deploy/media -n $NS --timeout=120s\ni=0; while [ $i -lt 60 ] && [ \"$(kubectl get pods -n $NS -l app=media --no-headers | wc -l)\" != 2 ]; do sleep 1; i=$((i+1)); done\nsleep 5\nkubectl rollout restart deploy/media -n $NS\nkubectl rollout status deploy/media -n $NS --timeout=120s\ni=0; while [ $i -lt 60 ] && [ \"$(kubectl get pods -n $NS -l app=media --no-headers | wc -l)\" != 2 ]; do sleep 1; i=$((i+1)); done\nkubectl logs loadgen -n $NS | tail -3\n\n# 유예 시간(terminationGracePeriodSeconds)은 Pod 삭제 때부터 센다. preStop 5초가 그 안에서 먼저 쓰이므로 유예 8초면 신호를 받은 뒤 3초밖에 없어, 25초짜리 요청은 SIGKILL 에 끊긴다. preStop 5초 + 처리 시간 25초보다 넉넉하게(60초) 잡으면 끝까지 받아 준다",
     S4, [chk(C_ALL, c_all_new('media')),
          chk('앱의 시작 명령·이미지·preStop 은 그대로다', c_args('media', ARGS4) + ' && [ "$(kubectl get deploy media -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].image} {.spec.template.spec.containers[0].lifecycle.preStop.exec.command[*]}\' 2>/dev/null)" = "nginx:1.27-alpine sleep 5" ]'),
          chk('롤아웃 때 쓰는 시간 값이 상한 안에 있다', 'g=$(kubectl get deploy media -n "$NS" -o jsonpath=\'{.spec.template.spec.terminationGracePeriodSeconds}\' 2>/dev/null); [ -n "$g" ] && [ "$g" -le 150 ]'),
          chk(C_LG, c_loadgen('media', LG4)),
          chk('그 롤아웃 동안 다운로드가 이어졌고 실패는 하나도 없다', c_nofail('media', 12))])

# ---------- 5. 시작 스크립트가 신호를 막는다 ----------
START = "#!/bin/sh\necho \"$HOSTNAME\" > /usr/share/nginx/html/index.html\nnginx -g 'daemon off;'\n"
Y5 = ('apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: start\n  labels: {lab: l783}\ndata:\n  start.sh: |\n' + ''.join('    ' + ln + '\n' for ln in START.rstrip('\n').split('\n')) +
      '---\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: web\n  labels: {lab: l783}\nspec:\n  replicas: 1\n  selector: {matchLabels: {app: web}}\n  template:\n    metadata:\n      labels: {app: web, lab: l783}\n    spec:\n'
      '      terminationGracePeriodSeconds: 30\n      containers:\n      - name: web\n        image: nginx:1.27-alpine\n        command: ["sh","/scripts/start.sh"]\n'
      '        readinessProbe: {httpGet: {path: /, port: 80}, periodSeconds: 1}\n        volumeMounts: [{name: scripts, mountPath: /scripts}]\n' + RES +
      '      volumes:\n      - name: scripts\n        configMap: {name: start}\n')
S5 = (CLEAN + '\ncat <<\'EOF\' | kubectl apply -n "$NS" -f - >/dev/null\n' + Y5 + 'EOF\nkubectl rollout status deploy/web -n "$NS" --timeout=120s >/dev/null\ntrue')
PODOK = ('P=""; i=0; while [ $i -lt 16 ]; do P=$(kubectl get pods -n "$NS" -l app=web --no-headers 2>/dev/null | awk \'$2=="1/1" && $3=="Running"{print $1; exit}\'); [ -n "$P" ] && break; sleep 0.5; i=$((i+1)); done; [ -n "$P" ] || exit 1; ')
b.nt('롤아웃 때 옛 Pod 가 30초씩 Terminating 으로 남는다',
     'Deployment `web`(Pod 1개)의 nginx 는 ConfigMap `start` 의 시작 스크립트 `/scripts/start.sh` 를 실행해 뜹니다. Pod 를 지우거나 롤아웃할 때마다 옛 Pod 가 종료 유예 시간(30초)을 끝까지 `Terminating` 으로 남아 있다가 강제로 끝납니다. nginx 자체는 종료 신호를 받으면 바로 끝나는 앱입니다.\n\n'
     '**유예 시간은 그대로 두고** 고쳐서, Pod 를 지우면 몇 초 안에 사라지게 하세요. 앱이 종료 신호를 받고 스스로 끝나야 합니다(신호를 받았다는 nginx 로그로 확인합니다). 시작 스크립트가 하던 일(`/` 가 Pod 이름을 보여 주는 것)은 유지하고, 새 Pod 가 Ready 가 되도록 반영까지 끝내세요.\n\n'
     '채점은 Ready 인 Pod 하나를 실제로 지워 7초 안에 사라지는지 봅니다. (Deployment 가 새 Pod 를 다시 띄웁니다)',
     'Pod 안에서 PID 1 이 무엇인지 보세요. 종료 신호는 PID 1 로 가는데, 그 프로세스가 nginx 가 맞습니까? 스크립트를 고쳐도 이미 떠 있는 Pod 는 어떻게 됩니까?',
     "kubectl exec deploy/web -n $NS -- sh -c 'cat /proc/1/cmdline | tr \"\\0\" \" \"; echo'\nkubectl get cm start -n $NS -o jsonpath='{.data.start\\.sh}'\ncat > /tmp/start.sh <<'EOF'\n#!/bin/sh\necho \"$HOSTNAME\" > /usr/share/nginx/html/index.html\nexec nginx -g 'daemon off;'\nEOF\nkubectl create cm start -n $NS --from-file=/tmp/start.sh --dry-run=client -o yaml | kubectl label --local -f - lab=l783 -o yaml | kubectl apply -n $NS -f -\nkubectl rollout restart deploy/web -n $NS\nkubectl rollout status deploy/web -n $NS --timeout=120s\n\n# 스크립트의 마지막 줄이 nginx 를 그냥 실행하면 셸(sh)이 PID 1 로 남고 nginx 는 자식이 된다. 종료 신호(이 이미지는 SIGQUIT)는 PID 1 로 가는데 셸은 이를 자식에게 넘겨 주지 않아 30초 뒤 SIGKILL 이 온다. exec 로 셸을 nginx 로 바꾸면 nginx 가 PID 1 이 된다. ConfigMap 만 고치면 이미 뜬 Pod 의 프로세스는 그대로라 rollout restart 가 필요하다. 신호를 직접 받아 처리해야 하는 sleep 앞에 trap 을 거는 경우와 달리, 이미 신호를 잘 처리하는 서버(nginx)가 셸 래퍼 뒤에 숨어 신호를 못 받는 경우이고, 이 클러스터가 보내는 신호는 SIGQUIT 이며 nginx 로그의 종료 문구로 확인한다",
     S5, [chk('Pod 가 Ready 다', 'kubectl wait --for=condition=Ready pod -l app=web -n "$NS" --timeout=8s >/dev/null 2>&1'),
          chk('종료 유예 시간은 30초 이상 그대로다', 'g=$(kubectl get deploy web -n "$NS" -o jsonpath=\'{.spec.template.spec.terminationGracePeriodSeconds}\' 2>/dev/null); [ -z "$g" ] || [ "$g" -ge 30 ]'),
          chk('Pod 가 시작할 때 하던 일은 그대로다(첫 화면이 Pod 이름)', PODOK + '[ "$(kubectl exec "$P" -n "$NS" -- wget -q -O- -T 3 http://127.0.0.1/ 2>/dev/null | tr -d "[:space:]")" = "$P" ]'),
          chk('Pod 를 지우면 앱이 종료 신호를 받고 7초 안에 사라진다',
              PODOK + 'f=/tmp/.stop783.$$; kubectl logs -f "$P" -n "$NS" > $f 2>&1 & lp=$!; sleep 0.5; kubectl delete pod "$P" -n "$NS" --wait=false >/dev/null 2>&1; '
              'ok=1; i=0; while [ $i -lt 14 ]; do if ! kubectl get pod "$P" -n "$NS" >/dev/null 2>&1; then ok=0; break; fi; sleep 0.5; i=$((i+1)); done; '
              'kill $lp 2>/dev/null; grep -Eq "received.*shutting down" $f && grep -Eq "[0-9]: exit$" $f; g=$?; rm -f $f; [ $ok = 0 ] && [ $g = 0 ]')])

# ---------- 퀴즈 ----------
b.choice('preStop 12초에 유예 20초인데 앱 정리가 10초 걸린다',
         'Pod 의 `terminationGracePeriodSeconds` 는 20, preStop 은 `sleep 12` 입니다. 앱은 종료 신호를 받은 뒤 진행 중인 일을 정리하는 데 10초가 필요합니다. 이 Pod 를 지우면 어떻게 될까요?',
         '유예 시간을 언제부터 세는지, preStop 이 그 안에서 어떻게 쓰이는지 떠올려 보세요.',
         ['20초가 지나 SIGKILL 이 오고 정리가 도중에 끊긴다', '신호 뒤로 20초를 새로 세므로 정리를 마치고 끝난다', 'preStop 이 12초를 넘겨 훅 실패로 Pod 가 Error 가 된다', 'preStop 이 끝날 때까지 유예 시간은 멈춰 있다'], 0,
         '유예 시간은 Pod 삭제 시점부터 세고, preStop 도 그 안에서 실행됩니다. 12초 뒤에 종료 신호가 가고 남은 8초 동안 정리해야 하는데 10초가 필요하니, 20초에 SIGKILL 로 끊깁니다. 유예 시간은 preStop 시간과 정리 시간을 합한 값보다 커야 합니다. 시간이 새로 세어지거나 멈추지 않고, preStop 이 길다고 Pod 가 Error 가 되지도 않습니다.')
b.fill('컨테이너가 받는 종료 신호를 정하는 곳', '이 클러스터에서 nginx 이미지로 만든 컨테이너는 Pod 를 지울 때 SIGTERM 이 아니라 SIGQUIT 을 받아 하던 요청을 마치고 끝납니다. 이 이미지에서 그 신호는 이미지를 만들 때 Dockerfile 의 {0} 지시어로 정해 둔 값입니다.',
       '이미지에 담긴 정보 중 컨테이너를 멈출 때 보내는 신호를 담는 것을 떠올려 보세요.',
       'Dockerfile 의 {0} 지시어', ['STOPSIGNAL', 'ENTRYPOINT', 'HEALTHCHECK', 'EXPOSE'], [0],
       '`STOPSIGNAL` 이 컨테이너를 멈출 때 보낼 신호를 정합니다. 이 클러스터는 이미지에 적힌 값을 따라 nginx 에 SIGQUIT 을 보냅니다(우아한 종료). 새 쿠버네티스에는 Pod 쪽에서 신호를 정하는 `lifecycle.stopSignal` 도 생기고 있지만, 이 문제의 이미지는 STOPSIGNAL 을 따릅니다. `ENTRYPOINT` 는 실행할 명령, `HEALTHCHECK` 는 Docker 자체의 건강 점검, `EXPOSE` 는 포트 안내입니다.')
b.order('무중단인지 확인하는 순서', '배포 설정을 고친 뒤 정말 무중단이 되었는지 loadgen 로그로 확인하려 합니다. 고치기 전 상태를 기준으로 먼저 보고, 설정을 적용하며 시작된 롤아웃은 옛 설정의 Pod 가 내려가는 것이라 측정에 쓰지 않습니다. 확인용 롤아웃은 설정 적용 뒤에 따로 일으키고, 센 결과는 그 롤아웃의 옛 Pod 가 모두 사라진 뒤의 로그입니다. 알맞은 순서로 놓으세요.',
        '단계마다 앞 단계가 끝나 있어야 뜻이 있는지 따져 보세요.',
        ['방금 rollout restart 로 일으킨 롤아웃의 옛 Pod 가 모두 사라질 때까지 기다린다', '고치기 전 상태에서 loadgen 이 정상 응답을 찍는 것을 확인한다', '고친 설정으로 Deployment 를 바꿔 적용한다', '확인용 롤아웃의 시작 이후 로그에서 fail 줄 수를 센다', 'rollout restart 로 확인용 롤아웃을 한 번 일으킨다'], [1, 2, 4, 0, 3],
        '고치기 전 정상 상태를 먼저 확인하고(기준), 설정을 적용합니다. 적용으로 시작된 롤아웃에서는 옛 설정의 Pod 가 내려가므로 rollout restart 로 확인용 롤아웃을 한 번 더 일으켜 고친 설정을 가진 Pod 가 내려가게 합니다. (strategy 처럼 Pod 템플릿을 바꾸지 않는 수정은 적용만으로 롤아웃이 시작되지 않으므로 restart 가 꼭 필요하고, 템플릿을 바꾸는 수정은 적용이 곧 롤아웃이라 설정에 따라 순서 사이의 일이 달라질 수 있습니다.) 옛 Pod 가 모두 사라진 뒤에야 내려가는 순간의 실패까지 로그에 들어 있으므로, 그때 확인용 롤아웃 시작 이후의 fail 을 셉니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''kubectl logs loadgen -n $NS | grep -c fail

# 앱은 뜨는 데 4초쯤 걸리는데 readinessProbe 가 없다
kubectl get deploy shop -n $NS -o yaml

# vi 가 열리면 name: web 과 같은 들여쓰기로 아래를 넣고 :wq 로 저장한다. 저장하면 롤아웃이 시작된다
#   readinessProbe:
#     httpGet: {path: /, port: 80}
#     periodSeconds: 1
kubectl edit deploy shop -n $NS
kubectl rollout status deploy/shop -n $NS --timeout=120s

# 옛 Pod 가 사라져 Pod 가 둘만 남을 때까지 몇 초 간격으로 다시 본다
kubectl get pods -n $NS -l app=shop
kubectl logs loadgen -n $NS | tail -5

# readinessProbe 가 없으면 컨테이너가 시작되는 즉시 Ready 라서 아직 포트를 열지 않은 새 Pod 가 엔드포인트에 들어간다. 프로브를 달면 nginx 가 응답하기 시작한 뒤에야 Ready 가 되고, 옛 Pod 는 새 Pod 가 Ready 가 된 다음에 내려간다. 프로브를 달아 시작된 롤아웃 자체가 이미 가장 최근 롤아웃이므로 한 번 더 할 필요는 없다''',
    2: '''kubectl logs loadgen -n $NS | grep -c fail

# RollingUpdateStrategy 가 100% max unavailable, 0 max surge 다. 옛 Pod 를 한꺼번에 내려도 된다는 뜻이다
kubectl describe deploy api -n $NS | grep Strategy

# 준비된 Pod 를 하나도 줄이지 않고, 새 Pod 를 하나 더 띄우며 바꾸게 한다
kubectl patch deploy api -n $NS -p '{"spec":{"strategy":{"rollingUpdate":{"maxSurge":1,"maxUnavailable":0}}}}'

# strategy 만 바꾸면 롤아웃이 시작되지 않으니 직접 일으킨다
kubectl rollout restart deploy/api -n $NS
kubectl rollout status deploy/api -n $NS --timeout=120s

# 옛 Pod 가 사라져 Pod 가 둘만 남을 때까지 몇 초 간격으로 다시 본다
kubectl get pods -n $NS -l app=api
kubectl logs loadgen -n $NS | tail -3

# maxUnavailable 100% 에 maxSurge 0 이면 옛 Pod 둘이 한꺼번에 내려가고 그제야 새 Pod 가 만들어져, 새 Pod 가 Ready 가 될 때까지 엔드포인트가 비어 있다. maxUnavailable 0(또는 50%)이면 옛 Pod 가 새 Pod 가 Ready 가 된 뒤에 내려가 항상 받아 주는 Pod 가 있다''',
    3: '''kubectl logs loadgen -n $NS | grep -c fail

# 종료 신호를 받기 전에 5초 쉬게 한다. 그동안 Service 가 이 Pod 를 대상에서 뺀다
kubectl patch deploy cart -n $NS -p '{"spec":{"template":{"spec":{"containers":[{"name":"web","lifecycle":{"preStop":{"exec":{"command":["sleep","5"]}}}}]}}}}'
kubectl rollout status deploy/cart -n $NS --timeout=120s

# 옛 Pod 가 사라져 Pod 가 둘만 남을 때까지 몇 초 간격으로 다시 본다
kubectl get pods -n $NS -l app=cart

# 몇 초 더 기다렸다가, 고친 설정을 가진 Pod 가 내려가도록 한 번 더 롤아웃한다
sleep 5
kubectl rollout restart deploy/cart -n $NS
kubectl rollout status deploy/cart -n $NS --timeout=120s

# 이번에도 Pod 가 둘만 남을 때까지 기다린다
kubectl get pods -n $NS -l app=cart
kubectl logs loadgen -n $NS | tail -3

# Pod 삭제와 동시에 컨테이너가 종료 신호를 받고 nginx 는 바로 리스닝을 닫지만, 엔드포인트가 바뀌어 kube-proxy 규칙에 반영되기까지는 잠깐 걸린다. 그 사이 온 요청이 거부된다. preStop 에서 몇 초 쉬면 그동안 nginx 가 계속 받아 준다(sleep 뒤에 신호가 간다). 고친 설정이 처음 롤아웃될 때는 옛 Pod 가 preStop 이 없는 채로 내려가므로 한 번 더 롤아웃해야 확인된다''',
    4: '''kubectl logs loadgen -n $NS | grep -c fail

# 유예 시간이 8초인데 preStop 이 그중 5초를 쓴다. 25초짜리 다운로드가 끝날 수 없다
kubectl get deploy media -n $NS -o yaml | grep -E -A 4 'preStop|terminationGracePeriodSeconds'

# preStop 5초 + 다운로드 25초보다 넉넉하게 늘린다
kubectl patch deploy media -n $NS -p '{"spec":{"template":{"spec":{"terminationGracePeriodSeconds":60}}}}'
kubectl rollout status deploy/media -n $NS --timeout=120s

# 옛 Pod 가 사라져 Pod 가 둘만 남을 때까지 몇 초 간격으로 다시 본다
kubectl get pods -n $NS -l app=media

# 몇 초 더 기다렸다가, 고친 설정을 가진 Pod 가 내려가도록 한 번 더 롤아웃한다
sleep 5
kubectl rollout restart deploy/media -n $NS
kubectl rollout status deploy/media -n $NS --timeout=120s

# 이번에도 Pod 가 둘만 남을 때까지 기다린다 (받던 다운로드가 끝나야 해서 30초쯤 걸린다)
kubectl get pods -n $NS -l app=media
kubectl logs loadgen -n $NS | tail -3

# 유예 시간(terminationGracePeriodSeconds)은 Pod 삭제 때부터 센다. preStop 5초가 그 안에서 먼저 쓰이므로 유예 8초면 신호를 받은 뒤 3초밖에 없어, 25초짜리 요청은 SIGKILL 에 끊긴다. preStop 5초 + 처리 시간 25초보다 넉넉하게(60초) 잡으면 끝까지 받아 준다''',
})

if __name__ == '__main__':
    preview(b)
