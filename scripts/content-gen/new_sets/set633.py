import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 633: kubectl debug 와 임시 컨테이너 손연습. 근거: docs/research/content_gap_2026-11-19/gap_k8s.md 권장(kubectl debug 와 임시 컨테이너)
# 학습자 권한(edit)에는 pods/ephemeralcontainers 를 고치는 권한이 없어(2026-11-24 확인) 실행 중인 Pod 에 임시 컨테이너를 붙일 수 없다.
# 그래서 Pod 를 새로 만드는 --copy-to 사본에 디버그 컨테이너를 더하고(--share-processes) 그 안에서 살핀다. 임시 컨테이너는 문제로 익힌다.
# 네임스페이스가 baseline 이라 --profile=general(SYS_PTRACE 추가)은 거부되고 --profile=baseline 은 된다.

CLEAN = ("rm -rf /tmp/*.txt; "
         "kubectl delete pod web web-debug web-general crash crash-debug -n $NS --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1; "
         "kubectl delete configmap web-conf -n $NS --ignore-not-found >/dev/null 2>&1")
WEB = ("kubectl run web -n $NS --image=nginx >/dev/null && "
       "kubectl wait --for=condition=ready pod/web -n $NS --timeout=120s >/dev/null")
CRASH = ("kubectl run crash -n $NS --image=busybox --command -- sh -c 'echo config missing; exit 1' >/dev/null && "
         "for i in $(seq 1 60); do [ \"$(kubectl get pod crash -n $NS -o jsonpath='{.status.containerStatuses[0].restartCount}' 2>/dev/null)\" -ge 1 ] 2>/dev/null && break; sleep 1; done")

S1 = CLEAN + "\n" + WEB
WEB_CUSTOM = """printf 'server {\\n    listen       8081;\\n    location / {\\n        root /usr/share/nginx/html;\\n    }\\n}\\n' > /tmp/default.conf
kubectl create configmap web-conf -n $NS --from-file=default.conf=/tmp/default.conf >/dev/null
kubectl apply -n $NS -f - <<YAML >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: web
spec:
  containers:
  - name: web
    image: nginx
    volumeMounts:
    - name: conf
      mountPath: /etc/nginx/conf.d
  volumes:
  - name: conf
    configMap:
      name: web-conf
YAML
kubectl wait --for=condition=ready pod/web -n $NS --timeout=120s >/dev/null"""
S3 = CLEAN + "\n" + WEB_CUSTOM + "\n" + "kubectl debug web -n $NS --copy-to=web-debug --image=busybox --share-processes -c dbg --profile=baseline -- sleep 3600 >/dev/null && kubectl wait --for=condition=ready pod/web-debug -n $NS --timeout=120s >/dev/null"
S4 = CLEAN + "\n" + CRASH

DBGP = lambda f: f"kubectl get pod web-debug -n $NS -o jsonpath='{{{f}}}' 2>/dev/null"

b = SetBuilder(633, 'kubectl debug 와 임시 컨테이너: 도구가 없는 컨테이너 살피기, 보안 수준과 디버그 프로필, 죽는 Pod 의 사본 만들기',
               '운영 이미지는 작게 만들려고 ps·nslookup 같은 도구를 빼는 경우가 많아, `kubectl exec` 로 들어가도 할 수 있는 일이 적습니다. `kubectl debug` 는 도구가 든 컨테이너를 붙여 같은 프로세스·파일을 살피게 해 줍니다. 실행 중인 Pod 에 **임시 컨테이너**를 붙이는 방법과, 디버그 컨테이너를 더한 **사본 Pod** 를 만드는 방법이 있습니다. 이 실습 환경은 임시 컨테이너를 붙일 권한이 없어 사본으로 실습합니다. 사본에서 앱의 프로세스와 파일을 보고, 보안 수준에 맞는 디버그 프로필을 고르고, 시작하자마자 죽는 Pod 는 명령을 바꾼 사본으로 살핍니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 9, 998, '🔬',
               [{"title": "실행 중인 Pod 디버깅", "url": "https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/"}, {"title": "임시 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/ephemeral-containers/"}], 10)

b.nt('ps 가 없는 컨테이너의 프로세스 보기', '`$NS` 의 Pod `web`(nginx)에서 프로세스를 보려고 `kubectl exec web -- ps` 를 하면 `ps` 가 없다고 나옵니다. `web` 은 그대로 두고, **busybox 디버그 컨테이너(이름 `dbg`, 명령 `sleep 3600`)를 더하고 프로세스 공간을 함께 쓰는 사본 Pod `web-debug`** 를 만드세요. 이 네임스페이스는 보안 수준이 baseline 이므로 디버그 프로필도 `baseline` 을 씁니다. 그다음 `dbg` 에서 `ps` 를 실행한 출력을 `/tmp/ps.txt` 에 저장하세요.',
     '사본을 만드는 옵션에 이미지, 컨테이너 이름, 프로세스 공유 옵션, 프로필을 함께 주고 `--` 뒤에 디버그 컨테이너의 명령을 씁니다. 사본이 Ready 가 되면 그 컨테이너로 exec 합니다.',
     "kubectl exec web -n $NS -- ps\nkubectl debug web -n $NS --copy-to=web-debug --image=busybox --share-processes -c dbg --profile=baseline -- sleep 3600\nkubectl wait --for=condition=ready pod/web-debug -n $NS --timeout=120s\nkubectl exec web-debug -n $NS -c dbg -- ps > /tmp/ps.txt\ncat /tmp/ps.txt\n\n# 프로세스 공간을 함께 쓰면 PID 1 은 pause, 그 뒤로 앱(nginx)의 프로세스가 보인다. 권한이 있는 환경이라면 kubectl debug -it web --image=busybox --target=web 으로 사본 없이 임시 컨테이너를 붙인다",
     S1, [chk('앱의 프로세스가 보인다', 'grep -q "nginx: master process" /tmp/ps.txt'),
          chk('사본이 프로세스 공간을 함께 쓴다', '[ "$(' + DBGP('.spec.shareProcessNamespace') + ')" = true ]'),
          chk('사본에 busybox 디버그 컨테이너가 있다', '[ "$(' + DBGP('.spec.containers[?(@.name=="dbg")].image') + ')" = busybox ]'),
          chk('원래 Pod 는 그대로다', '[ "$(kubectl get pod web -n $NS -o jsonpath=\'{.spec.containers[*].name}\')" = web ]')])

b.nt('디버그 프로필이 거부될 때', '디버그 프로필 `general` 은 디버그 컨테이너에 프로세스를 추적하는 권한(`SYS_PTRACE`)을 더해 줍니다. 1번과 같은 방법으로 사본 `web-general` 을 만들되 `--profile=general` 로 만들어 보고, 그 **오류 출력**을 `/tmp/err.txt` 에 저장하세요.',
     '1번의 명령에서 사본 이름과 프로필만 바꿔 실행하고, 표준 오류를 파일로 보내세요.',
     "kubectl debug web -n $NS --copy-to=web-general --image=busybox --share-processes -c dbg --profile=general -- sleep 3600 2> /tmp/err.txt\ncat /tmp/err.txt\n\n# baseline 은 기본 외 capability 추가를 막는다. 그래서 baseline 네임스페이스에서는 --profile=baseline 을 쓴다(restricted 는 루트 실행을 막아 busybox 같은 이미지가 뜨지 못한다). 프로필을 생략하면 legacy 로 동작하며 경고가 나온다",
     S1, [chk('거부 메시지를 저장했다', 'grep -q "violates PodSecurity" /tmp/err.txt'),
          chk('어긴 권한이 메시지에 있다', 'grep -q "SYS_PTRACE" /tmp/err.txt')])

b.nt('앱 컨테이너의 파일 읽기', '사본 `web-debug` 가 준비돼 있습니다. 디버그 컨테이너 `dbg` 는 nginx 와 프로세스 공간을 함께 쓰므로, nginx 프로세스의 `/proc/<PID>/root` 를 통해 **nginx 컨테이너의 파일**을 볼 수 있습니다. `dbg` 에서 nginx 의 `/etc/nginx/conf.d/default.conf` 를 읽어, 첫 번째 `listen` 줄의 **포트 번호**를 `/tmp/port.txt` 에 저장하세요. (숫자만. 이 Pod 는 기본값이 아닌 설정을 씁니다)',
     '먼저 nginx master 프로세스의 PID 를 찾으세요(busybox 에 프로세스 이름으로 PID 를 찾는 명령이 있습니다). 그 PID 의 root 아래에 nginx 컨테이너의 파일 시스템이 보입니다.',
     "pid=$(kubectl exec web-debug -n $NS -c dbg -- pgrep -f 'nginx: master')\nkubectl exec web-debug -n $NS -c dbg -- cat /proc/$pid/root/etc/nginx/conf.d/default.conf | awk '/listen/ {gsub(\";\", \"\", $2); print $2; exit}' > /tmp/port.txt\ncat /tmp/port.txt\n\n# 디버그 컨테이너와 앱 컨테이너는 파일 시스템이 따로라 /etc/nginx 를 바로 볼 수 없다. /proc/<PID>/root 는 그 프로세스가 보는 루트다",
     S3, [chk('저장한 값이 맞다', '[ "$(tr -d "[:space:]" < /tmp/port.txt)" = 8081 ]')])

b.nt('죽는 Pod 의 사본으로 살피기', '`$NS` 의 Pod `crash` 는 시작하자마자 끝나 계속 재시작합니다. 앱이 곧바로 끝나므로 디버그 컨테이너를 붙여도 볼 앱 프로세스가 없습니다. 원래 Pod 는 그대로 두고, **명령만 `sleep 3600` 으로 바꾼 사본 Pod `crash-debug`** 를 만들어 Ready 로 만드세요.',
     '`kubectl debug` 에는 Pod 를 고치지 않고 새 이름의 사본을 만드는 옵션이 있습니다. 명령을 바꿀 컨테이너 이름을 함께 주세요. 이 네임스페이스의 보안 수준에 맞는 프로필도 잊지 마세요.',
     "kubectl logs crash -n $NS --previous\nkubectl debug crash -n $NS --copy-to=crash-debug --container=crash --profile=baseline -- sleep 3600\nkubectl wait --for=condition=ready pod/crash-debug -n $NS --timeout=120s\nkubectl exec crash-debug -n $NS -- ls /\n\n# 사본 안에서 설정 파일·환경 변수를 확인하고 원래 명령을 손으로 실행해 본다. 다 쓰면 kubectl delete pod crash-debug",
     S4, [chk('사본 Pod 가 Ready 다', '[ "$(kubectl get pod crash-debug -n $NS -o jsonpath=\'{.status.conditions[?(@.type=="Ready")].status}\' 2>/dev/null)" = True ]'),
          chk('사본의 명령이 바뀌었다', 'kubectl get pod crash-debug -n $NS -o jsonpath=\'{.spec.containers[?(@.name=="crash")].command[*]} {.spec.containers[?(@.name=="crash")].args[*]}\' | grep -q "sleep 3600"'),
          chk('원래 Pod 는 그대로다', '[ "$(kubectl get pod crash -n $NS -o jsonpath=\'{.spec.containers[0].command[2]}\')" = "echo config missing; exit 1" ]')])

b.choice('exec 와 debug', '`kubectl exec` 대신 `kubectl debug` 로 임시 컨테이너를 붙여야 하는 상황으로 가장 알맞은 것은?', '두 명령이 어느 컨테이너 안에서 명령을 실행하는지 비교해 보세요.',
         ['앱 이미지에 셸·ps 같은 도구가 없어 exec 로는 살필 수 없을 때', '앱 컨테이너에 이미 bash 와 필요한 도구가 모두 들어 있을 때', 'Pod 를 지우지 않고 앱 컨테이너의 이미지를 새 버전으로 바꾸고 싶을 때', '노드를 재부팅해 쌓인 컨테이너들을 정리하고 싶을 때'], 0,
         'exec 는 기존 컨테이너 안에서 실행하므로 그 이미지에 있는 도구만 씁니다. debug 는 도구가 든 다른 이미지를 임시 컨테이너로 붙여 같은 Pod 를 살핍니다. 임시 컨테이너는 앱 이미지를 바꾸는 도구가 아닙니다.')

b.choice('--target 의 역할', '임시 컨테이너를 붙일 때 `--target=web` 을 주면 무엇이 달라질까요?', '사본에서 쓴 --share-processes 와 비슷한 목적의 옵션입니다. 임시 컨테이너는 기본으로는 앱 컨테이너의 프로세스를 보지 못합니다.',
         ['web 컨테이너와 프로세스 공간을 함께 써 그 프로세스가 보인다', 'web 컨테이너의 이미지를 임시 컨테이너가 그대로 이어받는다', 'web 컨테이너가 멈추고 임시 컨테이너가 대신 요청을 받는다', 'web 컨테이너의 로그가 임시 컨테이너 출력으로 옮겨진다'], 0,
         '`--target` 은 대상 컨테이너의 프로세스 네임스페이스에 들어가게 해, 그 컨테이너의 프로세스가 보이고 `/proc/<pid>/root` 로 파일도 볼 수 있습니다. 이미지·요청·로그는 그대로입니다.')

b.choice('임시 컨테이너를 쓸 수 없는 경우', '시작하자마자 `exit 1` 로 끝나 계속 재시작하는 Pod 를 살필 때 임시 컨테이너보다 `--copy-to` 사본이 나은 이유로 알맞은 것은?', '임시 컨테이너는 이미 실행 중인 Pod 에 붙습니다.',
         ['사본은 명령을 바꿔 컨테이너를 살려 둔 채 살필 수 있어서', '사본을 만들면 원래 Pod 의 오류가 자동으로 고쳐져서', '임시 컨테이너는 재시작하는 Pod 에 붙이면 Pod 가 지워져서', '사본은 다른 네임스페이스에 만들어져 보안 수준을 피할 수 있어서'], 0,
         '원래 컨테이너가 곧바로 끝나면 같은 프로세스를 살필 틈이 없습니다. `--copy-to` 로 명령을 `sleep` 처럼 바꾼 사본을 만들면 같은 이미지·설정으로 살아 있는 컨테이너에 들어가 원인을 찾을 수 있습니다. 사본은 같은 네임스페이스에 만들어집니다.')

b.fill('사본 Pod 만들기', '원래 Pod `crash` 는 그대로 두고, 명령을 바꾼 사본 `crash-debug` 를 만들려 합니다. 빈칸을 채우세요.', '4번 실습에서 쓴 옵션입니다.',
       'kubectl debug crash --{0}=crash-debug --container=crash --profile=baseline -- sleep 3600', ['copy-to', 'target', 'image', 'share-processes'], [0],
       '`--copy-to` 는 새 이름의 사본 Pod 를 만듭니다. `--target` 은 임시 컨테이너의 대상 지정, `--image` 는 쓸 이미지, `--share-processes` 는 사본에서 프로세스 공간을 함께 쓸지 정합니다.')

b.order('도구 없는 컨테이너 살피는 흐름', '도구가 없는 운영 컨테이너에서 문제를 살피려 합니다. **컨테이너 안에 들어가지 않고 보는 확인을 먼저 하고, 그다음 들어가 보고, 안 되면 디버그 컨테이너를 붙이고, 원인을 찾으면 고쳐 다시 배포하는** 순서로 놓으세요.', '밖에서 보는 방법과 안에서 보는 방법을 구분해 보세요.',
        ['임시 컨테이너를 대상 지정으로 붙여 프로세스·파일을 본다', 'kubectl logs 와 describe 로 증상을 먼저 본다', '살핀 결과로 이미지나 설정을 고쳐 다시 배포한다', 'exec 로 들어가 보려다 도구가 없음을 확인한다'], [1, 3, 0, 2],
        '로그와 이벤트로 증상을 먼저 보고, exec 를 시도해 도구가 없으면 임시 컨테이너를 대상 지정으로 붙여 살핀 뒤, 원인을 고쳐 다시 배포합니다. 임시 컨테이너는 Pod 를 새로 만들면 사라집니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''# nginx master 의 PID 를 찾는다
kubectl exec web-debug -n $NS -c dbg -- pgrep -f 'nginx: master'

# 그 PID 의 root 아래가 nginx 컨테이너의 파일 시스템이다
kubectl exec web-debug -n $NS -c dbg -- grep listen /proc/7/root/etc/nginx/conf.d/default.conf

echo 8088 > /tmp/port.txt

# 디버그 컨테이너와 앱 컨테이너는 파일 시스템이 따로라 /etc/nginx 를 바로 볼 수 없다. /proc/<PID>/root 는 그 프로세스가 보는 루트다''',
})

if __name__ == '__main__':
    preview(b)
