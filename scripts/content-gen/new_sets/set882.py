import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 882: k8s 단원 61 쉬운 실습. 퀴즈 153·295(자원 한도, 컨테이너 보안 기본, ServiceAccount) 바로 뒤에 둔다 (2026-12-02, "퀴즈로 배웠으면 실습").
# 비교한 세트: 481(runAsUser·readOnlyRootFilesystem·drop ALL·토큰 끄기를 YAML 로 직접 설정, 심화), 351(쿼터 Used/Hard·LimitRange 기본값, 65),
#   487:9(serviceAccountName 지정), 492:8(set serviceaccount), 720:1(읽기 전용 루트에서 죽는 웹서버, 심화), 818:1(토큰이 든 Pod, 심화).
# 새 각도(설정하지 않고 돌고 있는 Pod 에서 확인하는 쉬운 손연습): exec id 로 실제 사용자 번호 읽기, 읽기 전용 루트에서 쓸 수 있는 곳(emptyDir) 찾아 쓰기,
#   토큰이 마운트되지 않은 Pod 를 파일 경로로 가려내기, 쿼터에 막힌 이유를 이벤트에서 읽기.
# 허점(받아들임): 4번 답(pods)은 고정이라 추측할 수 있다. 입문 과제라 이벤트를 읽는 흐름을 익히는 데 둔다.
# 이미지는 quest-images.txt 의 busybox:1.36 만 쓴다.

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt; "
         "kubectl delete deploy,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

def pod(name, spec_extra='', ctr_extra='', vol=''):
    return f"""cat <<EOF | kubectl apply {N} -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: {name}
spec:
  terminationGracePeriodSeconds: 1
{spec_extra}  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sh, -c, 'exec sleep 7200']
{ctr_extra}{vol}EOF"""

def ready(*names):
    return "kubectl wait --for=condition=ready " + ' '.join('pod/' + n for n in names) + " " + N + " --timeout=120s >/dev/null 2>&1"

# 1: 무작위 사용자 번호(1000~1999)로 도는 Pod
UID = ("u=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 1000 + 1000 ))\n"
       + pod('app', spec_extra='  securityContext: {runAsUser: $u, runAsNonRoot: true}\n') + "\n" + ready('app'))

# 2: 루트가 읽기 전용이고 /cache 만 emptyDir
RO = pod('ro', ctr_extra='    securityContext: {readOnlyRootFilesystem: true}\n    volumeMounts: [{name: cache, mountPath: /cache}]\n',
         vol='  volumes: [{name: cache, emptyDir: {}}]\n') + "\n" + ready('ro')

# 3: 셋 중 하나만 토큰을 끈다. 어느 것인지는 실행마다 바뀐다
TOKEN = ("set -- alpha beta gamma; k=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 3 + 1 )); eval off=\\${$k}\n"
         "for n in alpha beta gamma; do\n"
         "  if [ $n = $off ]; then x='  automountServiceAccountToken: false'; else x=''; fi\n"
         "  cat <<EOF | kubectl apply " + N + " -f - >/dev/null\n"
         "apiVersion: v1\nkind: Pod\nmetadata:\n  name: $n\nspec:\n  terminationGracePeriodSeconds: 1\n$x\n  containers:\n  - name: main\n    image: busybox:1.36\n    " + RES + "\n    command: [sh, -c, 'exec sleep 7200']\nEOF\n"
         "done\n" + ready('alpha', 'beta', 'gamma'))
NOTOKEN = ("for n in alpha beta gamma; do v=$(kubectl get pod $n " + N + " -o jsonpath='{.spec.automountServiceAccountToken}' 2>/dev/null); [ \"$v\" = false ] && echo $n; done")

# 4: 쿼터(pods=12)를 Pod 로 채워 Deployment 가 Pod 를 만들지 못하게 한다
QUOTA = ("for i in $(seq 1 12); do kubectl run fill-$i --image=busybox:1.36 --restart=Never " + N + " --overrides='{\"spec\":{\"terminationGracePeriodSeconds\":1,\"containers\":[{\"name\":\"fill-'$i'\",\"image\":\"busybox:1.36\",\"command\":[\"sleep\",\"7200\"],\"resources\":{\"requests\":{\"cpu\":\"5m\",\"memory\":\"8Mi\"},\"limits\":{\"cpu\":\"10m\",\"memory\":\"16Mi\"}}}]}}' >/dev/null 2>&1; done\n"
         "kubectl create deployment shop --image=busybox:1.36 " + N + " -- sleep 7200 >/dev/null 2>&1\n"
         "for i in $(seq 1 60); do kubectl get events " + N + " --field-selector reason=FailedCreate 2>/dev/null | grep -q 'exceeded quota' && break; sleep 1; done")

b = SetBuilder(882, '돌고 있는 Pod 의 보안 설정 확인 손연습: 실제 사용자 번호, 읽기 전용 루트, 토큰 없는 Pod, 쿼터에 막힌 이유',
               '앞 퀴즈에서 읽은 컨테이너 보안 기본과 ServiceAccount, 쿼터를 돌고 있는 Pod 에서 직접 확인합니다. exec 로 실제 사용자 번호 읽기, 읽기 전용 루트에서 쓸 수 있는 곳 찾기, 토큰이 마운트되지 않은 Pod 가려내기, 쿼터 때문에 Pod 가 안 생길 때 이벤트로 이유 읽기를 한 문제에 하나씩 다룹니다.',
               'k8s', 'k8s', 61, 0, '🛡️',
               [{"title": "Pod 보안 컨텍스트 설정", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "ServiceAccount 설정", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/"}, {"title": "리소스 쿼터", "url": "https://kubernetes.io/docs/concepts/policy/resource-quotas/"}], 882)
b.use_case = '보안 점검에서 "이 Pod 는 root 로 도나요, 토큰이 들어 있나요" 같은 질문에 답하거나, 배포했는데 Pod 가 하나도 안 생길 때 원인을 찾는 데 써요.'

# 1
b.nt('Pod 가 실제로 도는 사용자 번호 읽기',
     '`app` Pod 의 컨테이너가 **실제로 도는 사용자 번호(UID)** 를 `/tmp/uid.txt` 에 숫자로 적으세요. 보안 점검에서 root(0)가 아닌지 확인하는 일입니다.',
     '`kubectl exec 이름 -- id -u` 는 Pod 안에서 지금 사용자 번호를 보여 줍니다.',
     "kubectl exec app -- id\nkubectl exec app -- id -u > /tmp/uid.txt\n\n# 이미지에 적힌 사용자보다 Pod 의 securityContext.runAsUser 가 이긴다. 그래서 YAML 보다 실제 프로세스에서 확인하는 것이 확실하다",
     CLEAN + "\n" + UID,
     [chk('숫자를 저장했다', 'grep -Eq "^[[:space:]]*[0-9]+[[:space:]]*$" /tmp/uid.txt'),
      chk('컨테이너의 실제 사용자 번호와 같다', 'e=$(kubectl exec app ' + N + ' -- id -u 2>/dev/null | tr -d "[:space:]"); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/uid.txt)" = "$e" ]')])

# 2
b.nt('읽기 전용 루트에서 쓸 수 있는 곳에 쓰기',
     '`ro` Pod 안에 `ok` 라는 빈 파일을 하나 만드세요. 이 Pod 는 루트 파일시스템이 **읽기 전용**이라 `/tmp` 에도 쓸 수 없고, 쓰기용으로 붙여 둔 폴더가 하나 있습니다.',
     '`kubectl describe pod ro` 의 Mounts 에서 붙어 있는 폴더를 찾고, `kubectl exec ro -- touch 그폴더/ok` 로 만드세요. `/tmp` 에 해 보면 Read-only file system 오류가 납니다.',
     "kubectl exec ro -- touch /tmp/ok        # Read-only file system\nkubectl describe pod ro | grep -A3 Mounts\nkubectl exec ro -- touch /cache/ok\n\n# readOnlyRootFilesystem 을 켠 Pod 는 쓰기가 필요한 곳(캐시·임시 폴더)만 emptyDir 같은 볼륨으로 붙인다",
     CLEAN + "\n" + RO,
     [chk('쓰기용 폴더에 ok 파일이 있다', 'kubectl exec ro ' + N + ' -- test -f /cache/ok'),
      chk('루트는 여전히 읽기 전용이다', '[ "$(kubectl get pod ro ' + N + ' -o jsonpath=\'{.spec.containers[0].securityContext.readOnlyRootFilesystem}\' 2>/dev/null)" = true ]')])

# 3
b.nt('API 토큰이 없는 Pod 가려내기',
     'Pod `alpha`·`beta`·`gamma` 중 **ServiceAccount 토큰이 마운트되지 않은** Pod 하나의 이름을 `/tmp/notoken.txt` 에 적으세요.',
     '토큰은 Pod 안의 `/var/run/secrets/kubernetes.io/serviceaccount/token` 에 들어 있습니다. 세 Pod 에 `kubectl exec 이름 -- ls 그경로` 를 해 보세요.',
     "for p in alpha beta gamma; do echo \"== $p\"; kubectl exec $p -- ls /var/run/secrets/kubernetes.io/serviceaccount; done\nfor p in alpha beta gamma; do kubectl exec $p -- test -f /var/run/secrets/kubernetes.io/serviceaccount/token || echo $p; done > /tmp/notoken.txt\n\n# 첫 줄로 눈으로 보고, 둘째 줄은 토큰 파일이 없는 Pod 이름만 저장한다. API 를 부르지 않는 앱은 automountServiceAccountToken: false 로 토큰을 빼 두면, 컨테이너가 털려도 토큰이 새지 않는다",
     CLEAN + "\n" + TOKEN,
     [chk('이름을 저장했다', '[ -s /tmp/notoken.txt ]'),
      chk('토큰이 없는 Pod 와 같다', 'e=$(' + NOTOKEN + '); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/notoken.txt)" = "$e" ]')])

# 4
b.nt('Pod 가 안 생기는 이유를 이벤트에서 읽기',
     'Deployment `shop` 을 만들었는데 Pod 가 하나도 생기지 않습니다. 이 네임스페이스의 쿼터 중 **어느 자원이 다 차서** 막혔는지 그 자원 이름(예: `requests.cpu`)을 `/tmp/full.txt` 에 적으세요.',
     'Pod 를 만드는 것은 ReplicaSet 이라 거부 이유는 이벤트에 남습니다. `kubectl get events` 에서 `exceeded quota` 줄을 찾고, `kubectl describe quota` 로 Used 와 Hard 가 같은 줄을 확인하세요.',
     "kubectl get events | grep 'exceeded quota'\nkubectl describe quota\necho pods > /tmp/full.txt\n\n# Deployment 는 만들어져도 Pod 는 ReplicaSet 이 만들 때 쿼터 검사를 받는다. 그래서 오류가 kubectl 화면이 아니라 이벤트에 남는다",
     CLEAN + "\n" + QUOTA,
     [chk('자원 이름을 저장했다', '[ -s /tmp/full.txt ]'),
      chk('다 찬 쿼터 자원과 같다', 'a=$(tr -d "[:space:]" < /tmp/full.txt); h=$(kubectl get resourcequota ' + N + ' -o jsonpath=\'{.items[0].status.hard.pods}\' 2>/dev/null); u=$(kubectl get resourcequota ' + N + ' -o jsonpath=\'{.items[0].status.used.pods}\' 2>/dev/null); [ -n "$h" ] && [ "$h" = "$u" ] && [ "$a" = pods ]')])

b.choice('runAsNonRoot 만 켠 root 이미지',
         '이미지의 기본 사용자가 root 인데 Pod 에 `runAsNonRoot: true` 만 적고 `runAsUser` 는 적지 않았습니다. 이 Pod 는 어떻게 될까요?',
         'runAsNonRoot 는 사용자를 바꿔 주는 설정이 아니라 검사하는 설정입니다.',
         ['컨테이너가 시작되지 않고 CreateContainerConfigError 가 난다', '자동으로 사용자 1000 으로 바뀌어 실행된다', 'root 로 그대로 실행되고 경고만 남는다', 'Pod 생성 자체가 API 에서 거부된다'], 0,
         'runAsNonRoot 는 실행 직전에 사용자가 0 이 아닌지 검사만 합니다. 이미지 기본 사용자가 root 이고 runAsUser 로 바꾸지 않았으면 kubelet 이 시작을 거부해 CreateContainerConfigError 가 됩니다. Pod 오브젝트는 만들어지므로 API 거부는 아닙니다.')

b.fill('토큰을 넣지 않기', 'API 를 부르지 않는 Pod 에 ServiceAccount 토큰이 마운트되지 않게 하는 필드입니다. 빈칸에 들어갈 이름을 고르세요.', 'auto 로 시작하는 필드입니다.',
       'spec:\n  {0}: false', ['automountServiceAccountToken', 'serviceAccountName', 'mountToken', 'disableServiceAccount'], [0],
       '`automountServiceAccountToken: false` 를 Pod 나 ServiceAccount 에 적으면 토큰 파일이 들어가지 않습니다. `serviceAccountName` 은 쓸 계정을 고르는 필드이고, 나머지는 없는 필드입니다.')

if __name__ == '__main__':
    preview(b)
