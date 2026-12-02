import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 881: k8s 단원 61 쉬운 실습. 퀴즈 151·294(Pod 수명주기, 이미지 정책, 라벨 셀렉터, 출력 고르기) 바로 뒤에 둔다 (2026-12-02, "퀴즈로 배웠으면 실습").
# 비교한 세트: 336(-l 'key in (a,b)', 라벨 떼기), 483(restartPolicy Never/OnFailure, lastState), 500(lastState.terminated.exitCode, -o name),
#   672:3(재시작 순위, 심화), 19·224(custom-columns), 798·823(첫걸음), 375(Init 에서 멈춘 Pod).
#   336:7·227:4(라벨 --overwrite, 그래서 넣지 않음), 339:5·500:7·483:4(종료 코드 읽기, 재시작하는 Pod 의 lastState).
# 새 각도: 재시작하지 않는 Pod 의 state.terminated 에서 종료 코드 읽기, 라벨이 없는 Pod 고르기(-l '!key'),
#   --sort-by 로 재시작이 가장 많은 Pod 찾기(672:3 심화와 같은 질문이지만 여기서 --sort-by 를 처음 쓴다).
# 허점(받아들임): 1번은 종료 코드가 2~9 라 추측으로 1/8. 입문 과제라 더 막지 않는다.
# 3번은 계속 죽는 Pod 가 하나뿐이라(나머지 둘은 재시작 0) 시간이 지나도 동점이 생기지 않는다.
# 이미지는 quest-images.txt 의 busybox:1.36 만 쓴다.

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt; "
         "kubectl delete deploy,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

def pod(name, labels, cmd, restart='Always'):
    return f"""cat <<EOF | kubectl apply {N} -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: {name}
  labels: {{{labels}}}
spec:
  restartPolicy: {restart}
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sh, -c, '{cmd}']
EOF"""

# 1: 종료 코드가 무작위(2~9)인 Never Pod
CODE = ("c=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 8 + 2 ))\n" + pod('report', 'app: report', 'echo report failed; exit $c', 'Never') + "\n"
        "for i in $(seq 1 90); do p=$(kubectl get pod report " + N + " -o jsonpath='{.status.phase}' 2>/dev/null); [ \"$p\" = Failed ] && break; sleep 1; done")
EXITCODE = "kubectl get pod report " + N + " -o jsonpath='{.status.containerStatuses[0].state.terminated.exitCode}'"

# 2: 라벨이 다른 Pod 다섯
LABELED = "\n".join([
    pod('cart', 'app: cart, team: shop', 'exec sleep 7200'),
    pod('pay', 'app: pay, team: billing', 'exec sleep 7200'),
    pod('batch-a', 'app: batch', 'exec sleep 7200'),
    pod('batch-b', 'app: batch, env: test', 'exec sleep 7200'),
    pod('search', 'app: search, team: shop', 'exec sleep 7200'),
]) + "\nkubectl wait --for=condition=ready pod --all " + N + " --timeout=120s >/dev/null 2>&1"
NOTEAM = "kubectl get pods " + N + " -l '!team' -o jsonpath='{range .items[*]}{.metadata.name}{\"\\n\"}{end}' | sort"

# 3: 재시작 횟수가 다른 Pod 셋. 이름은 무작위라 목록에서 골라야 한다
RESTARTS = ("s=$(head -c 2 /dev/urandom | od -An -tx1 | tr -d ' \\n')\n"
            + pod('worker-$s', 'app: worker', 'sleep 1; exit 1') + "\n"
            + pod('api-$s', 'app: api', 'exec sleep 7200') + "\n"
            + pod('web-$s', 'app: web', 'exec sleep 7200') + "\n"
            "for i in $(seq 1 100); do r=$(kubectl get pod worker-$s " + N + " -o jsonpath='{.status.containerStatuses[0].restartCount}' 2>/dev/null); "
            "[ \"${r:-0}\" -ge 2 ] && break; sleep 1; done")
TOPRESTART = ("kubectl get pods " + N + " -o jsonpath='{range .items[*]}{.status.containerStatuses[0].restartCount} {.metadata.name}{\"\\n\"}{end}' | sort -n | tail -1 | cut -d' ' -f2")

b = SetBuilder(881, 'Pod 수명주기와 라벨 손연습: 종료 코드 읽기, 라벨 없는 Pod 고르기, 재시작 많은 Pod',
               '앞 퀴즈에서 읽은 Pod 수명주기와 라벨 셀렉터를 직접 해 봅니다. 다시 시작하지 않는 Pod 의 종료 코드 읽기, 라벨이 없는 Pod 만 고르기, --sort-by 로 재시작이 가장 많은 Pod 찾기를 한 문제에 명령 하나씩 다룹니다.',
               'k8s', 'k8s', 61, 0, '🏷️',
               [{"title": "Pod 수명주기", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/"}, {"title": "라벨과 셀렉터", "url": "https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/"}, {"title": "kubectl 치트 시트", "url": "https://kubernetes.io/docs/reference/kubectl/quick-reference/"}], 881)
b.use_case = '배치 Pod 가 실패했을 때 종료 코드로 원인을 좁히거나, 라벨이 빠진 Pod 와 자꾸 재시작하는 Pod 를 빨리 골라낼 때 써요.'

# 1
b.nt('다시 시작하지 않는 Pod 의 종료 코드 읽기',
     '`report` Pod 가 끝난 **종료 코드**를 `/tmp/exitcode.txt` 에 숫자로 적으세요. 이 Pod 는 `restartPolicy: Never` 라 한 번 실패하고 그대로 멈춰 있습니다.',
     '`kubectl describe pod report` 의 State 아래 `Exit Code` 를 보세요. 값만 뽑으려면 jsonpath 로 `.status.containerStatuses[0].state.terminated.exitCode` 를 읽습니다.',
     "kubectl describe pod report | grep 'Exit Code'\nkubectl get pod report -o jsonpath='{.status.containerStatuses[0].state.terminated.exitCode}' > /tmp/exitcode.txt\n\n# 재시작하는 Pod 는 지난 실행이 lastState 에 남지만, Never 로 멈춘 Pod 는 지금 상태(state.terminated)에 남는다",
     CLEAN + "\n" + CODE,
     [chk('숫자를 저장했다', 'grep -Eq "^[[:space:]]*[0-9]+[[:space:]]*$" /tmp/exitcode.txt'),
      chk('report Pod 의 종료 코드와 같다', 'e=$(' + EXITCODE + ' 2>/dev/null); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/exitcode.txt)" = "$e" ]')])

# 2
b.nt('team 라벨이 없는 Pod 고르기',
     '`team` 라벨이 **아예 없는** Pod 의 이름을 한 줄에 하나씩 `/tmp/noteam.txt` 에 적으세요. 담당 팀을 정하지 않고 띄운 Pod 를 찾는 일입니다.',
     '라벨 셀렉터에서 키 앞에 `!` 를 붙이면 그 라벨이 없는 것을 고릅니다. 셸이 `!` 를 해석하지 않게 작은따옴표로 감싸세요: `-l \'!team\'`.',
     "kubectl get pods -l '!team' --show-labels\nkubectl get pods -l '!team' -o name | sed 's#^pod/##' > /tmp/noteam.txt\n\n# -l team 은 라벨이 있는 것, -l '!team' 은 없는 것, -l 'team!=shop' 은 값이 shop 이 아닌 것(라벨이 없는 것도 포함)이다",
     CLEAN + "\n" + LABELED,
     [chk('이름을 저장했다', '[ -s /tmp/noteam.txt ]'),
      chk('team 라벨이 없는 Pod 목록과 같다', 'e=$(' + NOTEAM + '); a=$(sed "s#^pod/##; s/[[:space:]]//g; /^$/d" /tmp/noteam.txt | sort); [ -n "$e" ] && [ "$a" = "$e" ]')])

# 3
b.nt('재시작이 가장 많은 Pod 찾기',
     '재시작(RESTARTS)이 **가장 많은** Pod 의 이름을 `/tmp/top.txt` 에 적으세요. Pod 이름 뒤에는 실행마다 다른 글자가 붙어 있습니다.',
     '`kubectl get pods` 의 RESTARTS 열을 보세요. Pod 가 많을 때는 `--sort-by=` 에 재시작 횟수 필드 경로를 주면 작은 값부터 정렬됩니다.',
     "kubectl get pods --sort-by=.status.containerStatuses[0].restartCount\nkubectl get pods --sort-by=.status.containerStatuses[0].restartCount -o name | tail -1 | sed 's#^pod/##' > /tmp/top.txt\n\n# --sort-by 는 작은 값부터 정렬한다. 재시작이 많은 Pod 는 CrashLoopBackOff 로 보이는 경우가 많다",
     CLEAN + "\n" + RESTARTS,
     [chk('이름을 저장했다', '[ -s /tmp/top.txt ]'),
      chk('재시작이 가장 많은 Pod 와 같다', 'e=$(' + TOPRESTART + ' 2>/dev/null); a=$(sed "s#^pod/##" /tmp/top.txt | tr -d "[:space:]"); [ -n "$e" ] && [ "$a" = "$e" ]')])

b.choice('Never 로 실패한 Pod 는',
         '`restartPolicy: Never` 인 Pod 의 컨테이너가 종료 코드 1 로 끝났습니다. `kubectl get pods` 에는 어떻게 보일까요?',
         '다시 띄우지 않는 정책입니다.',
         ['STATUS 가 Error 로 남고 RESTARTS 는 0 이다', 'CrashLoopBackOff 가 되고 RESTARTS 가 늘어난다', 'Completed 로 바뀐다', 'Pod 가 목록에서 바로 사라진다'], 0,
         'Never 는 실패해도 컨테이너를 다시 띄우지 않으므로 Pod 가 Error(phase Failed)로 남고 재시작 횟수는 0 입니다. CrashLoopBackOff 는 Always·OnFailure 로 계속 다시 띄울 때, Completed 는 종료 코드 0 일 때 보입니다.')

b.fill('라벨이 없는 것 고르기', '`team` 라벨이 없는 Pod 만 고르는 명령입니다. 빈칸에 들어갈 셀렉터를 고르세요.', '키 앞에 붙이는 기호 하나로 "없음" 을 나타냅니다.',
       "kubectl get pods -l '{0}'", ['!team', 'team!=', 'team=none', 'not team'], [0],
       "`-l '!team'` 은 team 라벨이 없는 것을 고릅니다. `team!=값` 은 값이 다른 것(라벨이 없는 것도 포함)을 고르고, 나머지는 셀렉터 문법이 아닙니다.")

if __name__ == '__main__':
    preview(b)
