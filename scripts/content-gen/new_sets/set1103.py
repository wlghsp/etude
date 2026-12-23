import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1103: k8s 기초(단원 6) 쉬운 실습 2 — Pod 상태 읽기와 kubectl 기본기. 948 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터 실습 채우기). 단원 6 은 실습 15%(21/139)로 k8s 에서 가장 낮다.
#   번호 1100~1149 는 이 작업용(코디네이터 2026-12-07).
# 퀴즈 130·288(YAML 필드와 Pod 상태 읽기), 128·287(용어와 kubectl 기본 명령), 46(kubectl 과 YAML 해부)을 손으로 한다.
# 비교한 세트: 948(kubelet 버전·되살아나는 Pod·ownerReferences·apply·diff·explain), 798(둘러보기·Events·죽은 컨테이너 로그·run·scale),
#   823(찾기·읽기·띄우기), 단원 7·8·60·65 실습(스케줄링·PDB·Ingress·DaemonSet).
# 새 각도: 네 가지 고장(이미지·반복 종료·자리 없음·설정 없음)을 상태 칸으로 가리기, 집합 기반 레이블 선택자, dry-run 으로 YAML 뼈대 만들어 고치기,
#   죽기 전 컨테이너의 로그(--previous), 컨테이너가 둘인 Pod 의 로그(-c), 레이블로 골라 지우기.
# 학습 계정은 자기 네임스페이스에 edit 권한(docs/specs/spec_k8s_session_permissions.md). 이미지는 quest-images.txt 의 nginx:1.27-alpine, busybox:1.36 만 쓴다.
# 정답은 ConfigMap expected 에 둔다(948 과 같음, 학습자가 읽을 수 있지만 위협 모델 안).

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt /tmp/*.yaml; "
         "kubectl delete cm expected app-config " + N + " --ignore-not-found >/dev/null 2>&1; kubectl delete deploy,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
EXP = "kubectl get cm expected " + N + " -o jsonpath='{.data.v}' 2>/dev/null"

def pod(name, image, extra='', labels='{}', cmd=None, env='', spec_extra=''):
    c = f"\n    command: [sh, -c, '{cmd}']" if cmd else ''
    return f"""---
apiVersion: v1
kind: Pod
metadata:
  name: {name}
  labels: {labels}
spec:
  terminationGracePeriodSeconds: 1{spec_extra}
  containers:
  - name: main
    image: {image}
    {extra or RES}{c}{env}
"""

# 1: 네 Pod 에 고장 하나씩(종류는 매번 섞는다)
BROKEN = ("set -- image crash unschedulable config; i=$(( $(date +%s) % 4 )); while [ $i -gt 0 ]; do x=$1; shift; set -- \"$@\" $x; i=$((i-1)); done\n"
          "kinds=\"$1 $2 $3 $4\"; exp=\"\"; k=0\n"
          "for t in $kinds; do k=$((k+1)); n=app$k; exp=\"$exp$n $t;\"\n"
          "  case $t in\n"
          "  image) cat <<EOF | kubectl apply " + N + " -f - >/dev/null\n" + pod('$n', 'nginx:1.27-alpine-nope') + "EOF\n;;\n"
          "  crash) cat <<EOF | kubectl apply " + N + " -f - >/dev/null\n" + pod('$n', 'busybox:1.36', cmd='echo starting; sleep 1; exit 2') + "EOF\n;;\n"
          "  unschedulable) cat <<EOF | kubectl apply " + N + " -f - >/dev/null\n" + pod('$n', 'busybox:1.36', cmd='sleep 3600', spec_extra='\n  nodeSelector: {disktype: etude-none}') + "EOF\n;;\n"
          "  config) cat <<EOF | kubectl apply " + N + " -f - >/dev/null\n" + pod('$n', 'busybox:1.36', cmd='sleep 3600', env="\n    envFrom: [{configMapRef: {name: app-config}}]") + "EOF\n;;\n"
          "  esac\ndone\n"
          "kubectl create configmap expected " + N + " --from-literal=v=\"$(echo \"$exp\" | tr ';' '\\n' | grep . | sort | tr '\\n' ';')\" >/dev/null\nsleep 12")

# 2: 레이블이 다른 Pod 여섯
LABELED = ("for spec in 'web1 web prod' 'web2 web staging' 'api1 api prod' 'api2 api dev' 'batch1 batch staging' 'cache1 cache staging'; do\n"
           "  set -- $spec\n  cat <<EOF | kubectl apply " + N + " -f - >/dev/null\n" + pod('$1', 'busybox:1.36', labels='{tier: $2, env: $3}', cmd='sleep 3600') + "EOF\ndone\n"
           "kubectl wait --for=condition=ready pod --all " + N + " --timeout=90s >/dev/null 2>&1")

# 4: 한 번 죽고 다시 도는 컨테이너. 죽기 전 마지막 줄에 토큰
PREV = ("t=$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \\n')\n"
        "kubectl create configmap expected " + N + " --from-literal=v=$t >/dev/null\n"
        "cat <<EOF | kubectl apply " + N + " -f - >/dev/null\n" + pod('worker', 'busybox:1.36',
            cmd='if [ -f /tmp/once ]; then echo second run; sleep 3600; fi; touch /tmp/once; echo loading; echo panic: lost lease token=$t; exit 1')
        .replace("/tmp/once", "/data/once").replace("    command:", "    volumeMounts: [{name: d, mountPath: /data}]\n    command:")
        + "  volumes: [{name: d, emptyDir: {}}]\nEOF\n"
        "for i in $(seq 1 60); do [ \"$(kubectl get pod worker " + N + " -o jsonpath='{.status.containerStatuses[0].restartCount}' 2>/dev/null)\" -ge 1 ] 2>/dev/null && break; sleep 1; done\n"
        "kubectl wait --for=condition=ready pod/worker " + N + " --timeout=60s >/dev/null 2>&1")

# 5: 컨테이너 둘(main nginx, 사이드카가 토큰을 찍는다)
SIDECAR = ("t=$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \\n')\n"
           "kubectl create configmap expected " + N + " --from-literal=v=$t >/dev/null\n"
           "cat <<EOF | kubectl apply " + N + " -f - >/dev/null\n"
           "apiVersion: v1\nkind: Pod\nmetadata:\n  name: web\nspec:\n  terminationGracePeriodSeconds: 1\n  containers:\n"
           "  - name: main\n    image: nginx:1.27-alpine\n    " + RES + "\n"
           "  - name: shipper\n    image: busybox:1.36\n    " + RES + "\n    command: [sh, -c, 'echo shipper started; echo upload session=$t; sleep 3600']\nEOF\n"
           "kubectl wait --for=condition=ready pod/web " + N + " --timeout=90s >/dev/null 2>&1")

# 6: 임시 Pod 셋(temp=true)과 남길 Pod 둘
TEMP = ("for spec in 'debug-a true' 'debug-b true' 'scratch true' 'web false' 'db false'; do\n  set -- $spec\n"
        "  cat <<EOF | kubectl apply " + N + " -f - >/dev/null\n" + pod('$1', 'busybox:1.36', labels='{temp: \"$2\"}', cmd='sleep 3600') + "EOF\ndone\n"
        "kubectl wait --for=condition=ready pod --all " + N + " --timeout=90s >/dev/null 2>&1\n"
        "kubectl create configmap expected " + N + " --from-literal=v=\"$(kubectl get pod web db " + N + " -o jsonpath='{.items[*].metadata.uid}')\" >/dev/null")

b = SetBuilder(1103, 'k8s 기초 손연습 2: 고장 난 Pod 가리기, 레이블로 고르기, YAML 뼈대 만들기, 죽기 전 로그, 컨테이너가 둘인 Pod, 골라 지우기',
               '퀴즈로 본 Pod 상태와 kubectl 기본 명령을 쉬운 실습으로 손에 익힙니다. 네 가지로 고장 난 Pod 를 상태 칸으로 가리고, 레이블 선택자로 Pod 를 고르고, '
               'dry-run 으로 YAML 뼈대를 만들어 고쳐 띄우고, 다시 시작한 컨테이너의 이전 로그를 보고, 컨테이너가 둘인 Pod 에서 원하는 컨테이너 로그를 읽고, 레이블로 골라 지웁니다.',
               'k8s', 'k8s', 6, 48, '🩺',
               [{"title": "Pod 수명주기", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/"},
                {"title": "레이블과 셀렉터", "url": "https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/"},
                {"title": "kubectl 빠른 참조", "url": "https://kubernetes.io/docs/reference/kubectl/quick-reference/"}], 1103)
b.use_case = 'Pod 가 안 뜰 때 상태만 보고 원인 종류를 가리고, 레이블·로그·dry-run 같은 kubectl 기본기로 바로 확인할 수 있어요.'

b.nt('고장 난 Pod 네 개를 상태로 가리기',
     'Pod `app1`~`app4` 가 모두 제대로 돌지 않습니다. 원인은 넷이 서로 다릅니다.\n\n'
     '- `image`: 이미지를 받지 못함\n- `crash`: 컨테이너가 계속 죽고 다시 시작됨\n- `unschedulable`: 놓을 노드가 없어 대기\n- `config`: 컨테이너가 참조하는 설정(ConfigMap)이 없음\n\n'
     '`/tmp/reasons.txt` 에 `Pod이름 원인` 을 한 줄씩, Pod 이름순으로 적으세요(예: `app1 crash`).',
     '`kubectl get pods` 의 STATUS 칸(ErrImagePull·ImagePullBackOff, CrashLoopBackOff·Error, Pending, CreateContainerConfigError)을 보세요. Pending 인 Pod 는 `kubectl describe pod 이름` 의 Events 에 `didn\'t match Pod\'s node affinity/selector` 처럼 놓을 노드가 없다는 말이 나옵니다.',
     "kubectl get pods\n"
     "for p in app1 app2 app3 app4; do\n  s=$(kubectl get pod $p --no-headers | awk '{print $3}')\n"
     "  case $s in\n    ErrImagePull|ImagePullBackOff) r=image;;\n    CrashLoopBackOff|Error|Completed|Running) r=crash;;\n    Pending) r=unschedulable;;\n    CreateContainerConfigError) r=config;;\n  esac\n  echo \"$p $r\"\ndone > /tmp/reasons.txt\ncat /tmp/reasons.txt\n\n"
     "# STATUS 는 컨테이너 상태의 reason 을 보여 준다. 컨테이너가 아직 없으면(Pending) 스케줄러 쪽, 있으면 kubelet 쪽 문제다\n"
     "# 자세한 원인은 describe 의 Events 와 kubectl logs(crash) 로 이어서 본다",
     CLEAN + "\n" + BROKEN,
     [chk('네 Pod 의 원인을 모두 맞게 적었다',
          '[ "$(grep . /tmp/reasons.txt 2>/dev/null | tr -s " " | sort | tr "\\n" ";")" = "$(' + EXP + ')" ]')])

b.nt('레이블 선택자로 Pod 고르기',
     'Pod 여섯 개에 `tier`(web·api·batch·cache)와 `env`(prod·staging·dev) 레이블이 붙어 있습니다. **tier 가 web 이나 api 이고, env 가 prod 가 아닌** Pod 의 이름을 한 줄에 하나씩, 이름순으로 `/tmp/picked.txt` 에 쓰세요. 이름을 보고 고르지 말고 레이블 선택자를 쓰세요.',
     '`kubectl get pods --show-labels` 로 레이블을 봅니다. 집합 기반 선택자는 `-l \'tier in (web,api),env!=prod\'` 처럼 씁니다(쉼표는 AND).',
     "kubectl get pods --show-labels\n"
     "kubectl get pods -l 'tier in (web,api),env!=prod' -o name | cut -d/ -f2 | sort > /tmp/picked.txt\ncat /tmp/picked.txt\n\n"
     "# Service·Deployment 도 같은 선택자로 Pod 를 고른다. 레이블은 '무엇인지', 선택자는 '누구를 고를지' 다",
     CLEAN + "\n" + LABELED,
     [chk('고른 Pod 가 선택자 결과와 같다',
          'w=$(kubectl get pods ' + N + ' -l "tier in (web,api),env!=prod" -o name 2>/dev/null | cut -d/ -f2 | sort); [ -n "$w" ] && [ "$(grep . /tmp/picked.txt 2>/dev/null | tr -d " " | sort)" = "$w" ]')])

b.nt('dry-run 으로 YAML 뼈대를 만들어 고쳐 띄우기',
     'Deployment YAML 을 처음부터 쓰지 말고 `kubectl create … --dry-run=client -o yaml` 로 뼈대를 만들어 `/tmp/shop.yaml` 에 저장하세요. 그 파일을 고쳐 아래대로 만든 뒤 `kubectl apply -f /tmp/shop.yaml` 로 띄웁니다.\n\n'
     '- 이름 `shop`, 이미지 `nginx:1.27-alpine`, 복제 `2`\n- 컨테이너에 환경 변수 `MODE=blue`\n- 컨테이너 자원: 요청 cpu `5m`·memory `8Mi`, 한도 cpu `50m`·memory `32Mi`',
     '`kubectl create deployment shop --image=nginx:1.27-alpine --replicas=2 --dry-run=client -o yaml > /tmp/shop.yaml` 로 뼈대를 만들고, `containers` 아래에 `env` 와 `resources` 를 넣습니다. 필드 이름은 `kubectl explain deployment.spec.template.spec.containers.env` 로 확인합니다.',
     "kubectl create deployment shop --image=nginx:1.27-alpine --replicas=2 --dry-run=client -o yaml > /tmp/shop.yaml\n"
     "sed -i 's#^        resources: {}#        env: [{name: MODE, value: blue}]\\n        resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}#' /tmp/shop.yaml\n"
     "cat /tmp/shop.yaml\nkubectl apply -f /tmp/shop.yaml\nkubectl rollout status deploy/shop\n\n"
     "# dry-run=client 는 서버에 보내지 않고 만들 YAML 만 찍는다. 필드 이름·들여쓰기 실수를 줄이는 가장 쉬운 방법이다\n"
     "# 파일을 저장소에 두고 apply 하면 그 파일이 기준(선언형)이 된다",
     CLEAN,
     [chk('/tmp/shop.yaml 로 apply 했다',
          'grep -q "name: shop" /tmp/shop.yaml && kubectl get deploy shop ' + N + ' -o jsonpath="{.metadata.annotations.kubectl\\.kubernetes\\.io/last-applied-configuration}" 2>/dev/null | grep -q MODE'),
      chk('이미지·복제·환경 변수·자원이 요구대로다',
          'j=\'{.spec.replicas} {.spec.template.spec.containers[0].image} {.spec.template.spec.containers[0].env[?(@.name=="MODE")].value} {.spec.template.spec.containers[0].resources.requests.cpu} {.spec.template.spec.containers[0].resources.requests.memory} {.spec.template.spec.containers[0].resources.limits.cpu} {.spec.template.spec.containers[0].resources.limits.memory}\'; '
          '[ "$(kubectl get deploy shop ' + N + ' -o jsonpath="$j" 2>/dev/null)" = "2 nginx:1.27-alpine blue 5m 8Mi 50m 32Mi" ]'),
      chk('Pod 두 개가 준비됐다',
          'kubectl rollout status deploy/shop ' + N + ' --timeout=8s >/dev/null 2>&1; [ "$(kubectl get deploy shop ' + N + ' -o jsonpath="{.status.readyReplicas}" 2>/dev/null)" = 2 ]')])

b.nt('다시 시작한 컨테이너의 이전 로그 보기',
     '`worker` 는 한 번 죽었다가 다시 시작돼 지금은 돌고 있습니다. 지금 로그에는 원인이 없습니다. **죽기 전** 컨테이너가 마지막에 찍은 줄의 `token=` 값을 `/tmp/token.txt` 에 쓰세요.',
     '`kubectl logs 이름` 은 지금 컨테이너의 로그입니다. 바로 앞 컨테이너의 로그는 `--previous`(`-p`) 로 봅니다. RESTARTS 칸이 1 이상이면 이전 로그가 남아 있습니다.',
     "kubectl get pod worker\nkubectl logs worker\nkubectl logs worker --previous\n"
     "kubectl logs worker --previous | grep -o 'token=[0-9a-f]*' | cut -d= -f2 > /tmp/token.txt\ncat /tmp/token.txt\n\n"
     "# CrashLoopBackOff 일 때 지금 로그가 비어 있으면 --previous 가 죽은 이유를 보여 준다\n"
     "# 이전 로그는 바로 앞 한 번분만 남는다. 오래 보관하려면 로그 수집기를 쓴다",
     CLEAN + "\n" + PREV,
     [chk('죽기 전 로그의 토큰을 찾았다', '[ "$(tr -d "[:space:]" < /tmp/token.txt)" = "$(' + EXP + ')" ]')])

b.nt('컨테이너가 둘인 Pod 에서 원하는 로그 읽기',
     '`web` Pod 에는 컨테이너가 둘(`main`, `shipper`) 있습니다. `kubectl logs web` 만으로는 원하는 로그가 안 나옵니다. 사이드카 `shipper` 의 로그에서 `session=` 값을 찾아 `/tmp/session.txt` 에 쓰세요.',
     '`kubectl get pod web -o jsonpath=\'{.spec.containers[*].name}\'` 로 컨테이너 이름을 봅니다. 특정 컨테이너 로그는 `kubectl logs web -c 컨테이너이름`. 모든 컨테이너를 한꺼번에 보려면 `--all-containers`.',
     "kubectl get pod web -o jsonpath='{.spec.containers[*].name}'; echo\n"
     "kubectl logs web -c shipper\nkubectl logs web -c shipper | grep -o 'session=[0-9a-f]*' | cut -d= -f2 > /tmp/session.txt\ncat /tmp/session.txt\n\n"
     "# 컨테이너가 여럿이면 kubectl 이 기본 컨테이너(첫째 또는 default-container 어노테이션)를 고른다. exec 도 -c 로 고른다",
     CLEAN + "\n" + SIDECAR,
     [chk('사이드카 로그의 session 값을 찾았다', '[ "$(tr -d "[:space:]" < /tmp/session.txt)" = "$(' + EXP + ')" ]')])

b.nt('레이블로 골라 임시 Pod 만 지우기',
     '디버깅하느라 띄운 임시 Pod 들에는 레이블 `temp=true` 가 붙어 있습니다. 이 Pod 들만 **한 명령으로** 지우세요. `temp=false` 인 `web`, `db` 는 남겨야 합니다.',
     '`kubectl delete pod -l temp=true` 처럼 선택자로 지웁니다. 지우기 전에 `kubectl get pods -l temp=true` 로 대상을 확인하세요.',
     "kubectl get pods -l temp=true\nkubectl delete pod -l temp=true --grace-period=1\nkubectl get pods --show-labels\n\n"
     "# 이름을 하나씩 적으면 빠뜨리거나 잘못 지우기 쉽다. 선택자로 먼저 get 해 보고 같은 선택자로 delete 한다",
     CLEAN + "\n" + TEMP,
     [chk('temp=true Pod 가 없다', '[ -z "$(kubectl get pods ' + N + ' -l temp=true -o name 2>/dev/null)" ]'),
      chk('web 과 db 는 처음 그대로다',
          'u=$(kubectl get pod web db ' + N + ' -o jsonpath="{.items[*].metadata.uid}" 2>/dev/null); [ -n "$u" ] && [ "$u" = "$(' + EXP + ')" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# STATUS 칸을 본다. ImagePullBackOff·ErrImagePull 은 image, CrashLoopBackOff·Error 는 crash,
# Pending 은 unschedulable, CreateContainerConfigError 는 config 다
kubectl get pods

# Pending 인 Pod 는 정말 놓을 노드가 없는지 Events 로 확인한다
kubectl describe pod app3 | tail -n 5

printf '%s\\n' 'app1 crash' 'app2 image' 'app3 unschedulable' 'app4 config' > /tmp/reasons.txt
cat /tmp/reasons.txt

# STATUS 는 컨테이너 상태의 reason 을 보여 준다. 컨테이너가 아직 없으면(Pending) 스케줄러 쪽, 있으면 kubelet 쪽 문제다
# 막 죽은 Pod 는 잠깐 Running 이나 Completed 로 보인다. RESTARTS 가 늘고 있으면 crash 다''',
})

if __name__ == '__main__':
    preview(b)
