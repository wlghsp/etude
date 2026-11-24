import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 632: Pod Security Admission 손연습. 근거: docs/research/content_gap_2026-11-19/gap_k8s.md 권장(Pod Security Admission)
# 학습자 네임스페이스에는 세션을 만들 때 pod-security.kubernetes.io/enforce=baseline 이 걸린다(backend/src/services/k8s-session.ts).
# 학습자는 네임스페이스 라벨을 바꿀 수 없으므로, baseline 에 거부되는 것을 직접 겪고 고치며, restricted 는 그 기준을 만족하는 Pod 를 써 보고 경고 샘플을 읽는다.

CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.log; "
         "kubectl delete deployment agent -n $NS --ignore-not-found --wait=true --timeout=90s >/dev/null 2>&1; "
         "kubectl delete pod tool logger safe -n $NS --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")

PRIV = """cat > /tmp/priv.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: tool
spec:
  containers:
  - name: tool
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
    securityContext:
      privileged: true
EOF"""

HOSTPATH = """cat > /tmp/logger.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: logger
spec:
  containers:
  - name: logger
    image: busybox
    command: ["sh", "-c", "date > /logs/start.txt && sleep 3600"]
    volumeMounts:
    - name: logs
      mountPath: /logs
  volumes:
  - name: logs
    hostPath:
      path: /var/log
EOF"""

AGENT = """cat > /tmp/agent.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: agent
spec:
  replicas: 1
  selector:
    matchLabels: {app: agent}
  template:
    metadata:
      labels: {app: agent}
    spec:
      hostNetwork: true
      containers:
      - name: agent
        image: busybox
        command: ["sh", "-c", "sleep 3600"]
EOF
kubectl apply -n $NS -f /tmp/agent.yaml >/dev/null 2>&1
for i in $(seq 1 30); do kubectl get events -n $NS --field-selector reason=FailedCreate -o name 2>/dev/null | grep -q . && break; sleep 1; done"""

WARN = """cat > /tmp/warn.log <<'EOF'
$ kubectl apply -f web.yaml
Warning: would violate PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "web" must set securityContext.allowPrivilegeEscalation=false), unrestricted capabilities (container "web" must set securityContext.capabilities.drop=["ALL"]), runAsNonRoot != true (pod or container "web" must set securityContext.runAsNonRoot=true), seccompProfile (pod or container "web" must set securityContext.seccompProfile.type to "RuntimeDefault" or "Localhost")
deployment.apps/web created
EOF
true"""

READY = lambda pod: f'[ "$(kubectl get pod {pod} -n $NS -o jsonpath=\'{{.status.conditions[?(@.type=="Ready")].status}}\' 2>/dev/null)" = True ]'
J = lambda pod, path: f"kubectl get pod {pod} -n $NS -o jsonpath='{{{path}}}' 2>/dev/null"

S0 = CLEAN + "\ntrue"
S1 = CLEAN + "\n" + PRIV
S3 = CLEAN + "\n" + HOSTPATH
S4 = CLEAN + "\n" + AGENT
S6 = CLEAN + "\n" + WARN

b = SetBuilder(632, 'Pod Security 손연습: 네임스페이스의 보안 수준, privileged·hostPath 거부와 고치기, Pod 가 안 생기는 Deployment, restricted 기준 맞추기',
               '쿠버네티스는 네임스페이스 라벨로 Pod 의 보안 수준을 강제합니다(Pod Security Admission). 수준은 privileged(제한 없음), baseline(알려진 위험만 막음), restricted(가장 엄격) 세 가지입니다. 이 실습 네임스페이스에는 baseline 이 걸려 있어, 위험한 설정을 넣으면 실제로 거부됩니다. 거부를 겪고 고치고, Deployment 는 만들어졌는데 Pod 가 생기지 않는 함정을 진단하고, restricted 기준을 만족하는 Pod 를 직접 씁니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 29, 997, '🛡️',
               [{"title": "Pod Security Admission", "url": "https://kubernetes.io/docs/concepts/security/pod-security-admission/"}, {"title": "Pod Security Standards", "url": "https://kubernetes.io/docs/concepts/security/pod-security-standards/"}], 8)

b.nt('내 네임스페이스의 보안 수준', 'Pod Security 는 네임스페이스의 라벨 `pod-security.kubernetes.io/enforce` 로 정합니다. 내 네임스페이스 `$NS` 에 **강제(enforce)로 걸린 수준**을 `/tmp/level.txt` 에 저장하세요. (값만)',
     '네임스페이스를 조회해 라벨을 보세요. jsonpath 에서 라벨 이름 안의 점(.) 앞에는 역슬래시를 붙여야 합니다.',
     "kubectl get ns $NS --show-labels\nkubectl get ns $NS -o jsonpath='{.metadata.labels.pod-security\\.kubernetes\\.io/enforce}' > /tmp/level.txt\ncat /tmp/level.txt\n\n# enforce 외에 audit(감사 로그에 남김)·warn(경고만 표시) 라벨도 같은 방식으로 걸 수 있다. 라벨은 네임스페이스를 고칠 권한이 있는 관리자만 바꾼다",
     S0, [chk('저장한 값이 맞다', '[ "$(tr -d "[:space:]" < /tmp/level.txt)" = "$(kubectl get ns $NS -o jsonpath=\'{.metadata.labels.pod-security\\.kubernetes\\.io/enforce}\')" ] && [ -s /tmp/level.txt ]')])

b.nt('privileged 컨테이너가 거부될 때', '`/tmp/priv.yaml` 은 디버깅 도구를 띄우려고 만든 Pod `tool` 입니다. 이대로 만들면 거부됩니다. 먼저 한 번 만들어 보고 **오류 출력**을 `/tmp/err.txt` 에 저장한 뒤, 거부 사유가 된 설정만 빼고 `/tmp/priv.yaml` 을 고쳐 **Pod `tool` 을 만들어 Ready** 로 만드세요. (이미지·명령은 그대로)',
     '거부 메시지에 어떤 설정이 어느 수준을 어겼는지 적혀 있습니다. 그 설정을 지우면 됩니다.',
     "kubectl apply -n $NS -f /tmp/priv.yaml 2> /tmp/err.txt\ncat /tmp/err.txt\nsed -i '/securityContext:/d; /privileged: true/d' /tmp/priv.yaml\nkubectl apply -n $NS -f /tmp/priv.yaml\nkubectl wait --for=condition=ready pod/tool -n $NS --timeout=120s\n\n# privileged 는 컨테이너에 호스트의 거의 모든 권한을 준다. baseline 이 막는 대표 항목이다",
     S1, [chk('거부 메시지를 저장했다', 'grep -q "violates PodSecurity" /tmp/err.txt'),
          chk('Pod 가 Ready 다', READY('tool')),
          chk('privileged 가 아니다', '[ "$(' + J('tool', '.spec.containers[0].securityContext.privileged') + ')" != true ]'),
          chk('이미지와 명령이 그대로다', '[ "$(' + J('tool', '.spec.containers[0].image') + ')" = busybox ] && [ "$(' + J('tool', '.spec.containers[0].command[2]') + ')" = "sleep 3600" ]')])

b.nt('호스트 경로 대신 쓸 볼륨', '`/tmp/logger.yaml` 의 Pod `logger` 는 시작 시각을 `/logs/start.txt` 에 남기려고 노드의 `/var/log` 를 붙이는데, baseline 은 노드 경로(hostPath)를 막습니다. 이 앱은 Pod 안에서만 파일을 쓰면 되므로, 볼륨을 **Pod 와 수명을 같이하는 빈 볼륨**으로 바꿔 `logger` 를 만들어 Ready 로 만드세요. (볼륨 이름 `logs` 와 마운트 경로는 그대로)',
     '먼저 만들어 보고 거부 메시지를 읽으세요. Pod 가 살아 있는 동안만 쓰는 임시 볼륨 종류가 있습니다.',
     "kubectl apply -n $NS -f /tmp/logger.yaml\nsed -i 's#    hostPath:#    emptyDir: {}#; /      path: \\/var\\/log/d' /tmp/logger.yaml\ncat /tmp/logger.yaml\nkubectl apply -n $NS -f /tmp/logger.yaml\nkubectl wait --for=condition=ready pod/logger -n $NS --timeout=120s\nkubectl exec logger -n $NS -- cat /logs/start.txt\n\n# hostPath 는 노드 파일을 읽고 쓸 수 있어 위험하다. 노드에 남겨야 하는 로그라면 DaemonSet 과 별도 권한이 있는 네임스페이스에서 다룬다",
     S3, [chk('Pod 가 Ready 다', READY('logger')),
          chk('볼륨이 빈 임시 볼륨이다', '[ -n "$(' + J('logger', '.spec.volumes[?(@.name=="logs")].emptyDir') + ')" ] && [ -z "$(' + J('logger', '.spec.volumes[?(@.name=="logs")].hostPath') + ')" ]'),
          chk('앱이 파일을 남겼다', 'kubectl exec logger -n $NS -- test -s /logs/start.txt 2>/dev/null')])

b.nt('Deployment 는 있는데 Pod 가 없다', '`$NS` 에 Deployment `agent` 를 만들었고 `kubectl apply` 도 성공했는데, Pod 가 하나도 생기지 않습니다. Deployment 를 만든 것은 거부되지 않았지만, 그 아래에서 Pod 를 만드는 쪽이 거부되고 있습니다. **ReplicaSet 의 이벤트에서 경고 Reason** 을 찾아 `/tmp/reason.txt` 에 저장하세요. (값만)',
     'Deployment → ReplicaSet → Pod 순서로 내려가며 보세요. Pod 를 만들지 못한 이유는 ReplicaSet 을 자세히 볼 때 나오는 이벤트에 있습니다.',
     "kubectl get deploy,rs,pod -n $NS -l app=agent\nkubectl describe rs -n $NS -l app=agent | tail -4\nkubectl get events -n $NS --field-selector reason=FailedCreate -o jsonpath='{.items[0].reason}' > /tmp/reason.txt\ncat /tmp/reason.txt\n\n# Pod Security 는 Pod 를 만드는 순간에만 검사한다. Deployment 자체는 통과하므로 apply 가 성공해도 Pod 가 0개일 수 있다",
     S4, [chk('저장한 값이 맞다', '[ "$(tr -d "[:space:]" < /tmp/reason.txt)" = FailedCreate ]')])

b.nt('Pod 가 생기게 고치기', '앞 문제의 Deployment `agent` 는 Pod 템플릿의 설정 하나 때문에 baseline 에 거부됩니다. `/tmp/agent.yaml` 에서 그 설정을 빼고 다시 적용해 **Pod 1개가 준비(Ready)** 되게 하세요. (이름·이미지·명령은 그대로)',
     'ReplicaSet 이벤트의 메시지에 어긴 항목이 적혀 있습니다.',
     "kubectl describe rs -n $NS -l app=agent | grep -i violates\nsed -i '/hostNetwork: true/d' /tmp/agent.yaml\nkubectl apply -n $NS -f /tmp/agent.yaml\nkubectl rollout status deployment/agent -n $NS --timeout=120s\n\n# 템플릿이 바뀌면 새 ReplicaSet 이 만들어지고 그쪽에서 Pod 가 생긴다",
     S4, [chk('Pod 가 준비됐다', '[ "$(kubectl get deployment agent -n $NS -o jsonpath=\'{.status.readyReplicas}\' 2>/dev/null)" = 1 ]'),
          chk('노드 네트워크를 쓰지 않는다', '[ "$(kubectl get deployment agent -n $NS -o jsonpath=\'{.spec.template.spec.hostNetwork}\')" != true ]'),
          chk('이미지와 명령이 그대로다', '[ "$(kubectl get deployment agent -n $NS -o jsonpath=\'{.spec.template.spec.containers[0].image}\')" = busybox ] && [ "$(kubectl get deployment agent -n $NS -o jsonpath=\'{.spec.template.spec.containers[0].command[2]}\')" = "sleep 3600" ]')])

b.nt('restricted 경고 읽기', '`/tmp/warn.log` 는 restricted 수준을 경고(warn) 모드로 걸어 둔 다른 네임스페이스에 Deployment 를 적용했을 때의 출력입니다. 경고에 적힌 항목마다 컨테이너가 설정해야 할 `securityContext` 의 필드 경로가 괄호 안에 있습니다. **고쳐야 할 필드 경로**(예: `securityContext.xxx`)를 `=` 앞까지만, 한 줄에 하나씩 이름순으로 `/tmp/fields.txt` 에 저장하세요. (seccompProfile 은 `securityContext.seccompProfile.type`)',
     '각 괄호 안의 "must set" 뒤에 경로가 있습니다. `=` 나 공백 앞까지 잘라 정렬하세요.',
     "grep -o 'must set securityContext[^ =]*' /tmp/warn.log | sed 's/must set //' | sort > /tmp/fields.txt\ncat /tmp/fields.txt\n\n# warn 모드는 막지 않고 경고만 한다. 그래서 deployment.apps/web created 가 함께 나온다. enforce 로 바꾸기 전에 warn 으로 먼저 걸어 고칠 곳을 찾는다",
     S6, [chk('필드 목록이 맞다', '[ "$(tr "\\n" " " < /tmp/fields.txt | xargs)" = "securityContext.allowPrivilegeEscalation securityContext.capabilities.drop securityContext.runAsNonRoot securityContext.seccompProfile.type" ]')])

b.nt('restricted 를 만족하는 Pod 쓰기', '앞 문제의 경고 네 가지를 모두 만족하는 Pod `safe` 를 `$NS` 에 만들어 Ready 로 만드세요. 이미지 `busybox`, 명령 `sleep 3600`, 컨테이너 이름 `safe` 입니다. 루트가 아닌 사용자로 돌도록 **사용자 번호 1000** 으로 실행하세요.',
     '컨테이너의 securityContext 에 경고에 나온 네 필드를 경고가 요구한 값으로 넣고, 사용자 번호를 함께 지정하세요.',
     "kubectl apply -n $NS -f - <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: safe\nspec:\n  containers:\n  - name: safe\n    image: busybox\n    command: [\"sh\", \"-c\", \"sleep 3600\"]\n    securityContext:\n      runAsNonRoot: true\n      runAsUser: 1000\n      allowPrivilegeEscalation: false\n      capabilities:\n        drop: [\"ALL\"]\n      seccompProfile:\n        type: RuntimeDefault\nEOF\nkubectl wait --for=condition=ready pod/safe -n $NS --timeout=120s\nkubectl exec safe -n $NS -- id\n\n# runAsNonRoot 만 두고 runAsUser 가 없으면, 이미지 기본 사용자가 root 인 busybox 는 시작하지 못한다(CreateContainerConfigError)",
     S0, [chk('Pod 가 Ready 다', READY('safe')),
          chk('이미지와 명령이 그대로다', '[ "$(' + J('safe', '.spec.containers[0].image') + ')" = busybox ] && [ "$(' + J('safe', '.spec.containers[0].command[2]') + ')" = "sleep 3600" ]'),
          chk('루트가 아닌 사용자로 돈다', '[ "$(kubectl exec safe -n $NS -- id -u 2>/dev/null)" = 1000 ]'),
          chk('권한 상승을 막았다', '[ "$(' + J('safe', '.spec.containers[0].securityContext.allowPrivilegeEscalation') + ')" = false ]'),
          chk('모든 capability 를 뺐다', J('safe', '.spec.containers[0].securityContext.capabilities.drop[*]') + ' | grep -qw ALL'),
          chk('seccomp 프로필이 맞다', '[ "$(' + J('safe', '.spec.containers[0].securityContext.seccompProfile.type') + ')" = RuntimeDefault ] || [ "$(' + J('safe', '.spec.securityContext.seccompProfile.type') + ')" = RuntimeDefault ]'),
          chk('루트 금지가 걸렸다', '[ "$(' + J('safe', '.spec.containers[0].securityContext.runAsNonRoot') + ')" = true ] || [ "$(' + J('safe', '.spec.securityContext.runAsNonRoot') + ')" = true ]')])

b.choice('세 가지 수준', 'Pod Security Standards 의 세 수준을 느슨한 것부터 엄격한 것 순으로 바르게 나열한 것은?', '아무것도 막지 않는 수준과, 알려진 위험만 막는 수준과, 모범 사례까지 요구하는 수준이 있습니다.',
         ['privileged → baseline → restricted', 'baseline → privileged → restricted', 'restricted → baseline → privileged', 'privileged → restricted → baseline'], 0,
         'privileged 는 제한이 없고, baseline 은 privileged 컨테이너·hostPath·hostNetwork 같은 알려진 위험을 막고, restricted 는 루트 금지·권한 상승 금지·capability 제거·seccomp 까지 요구합니다.')

b.choice('enforce·audit·warn', '네임스페이스에 `enforce=baseline` 과 `warn=restricted` 를 함께 걸었습니다. restricted 는 어기지만 baseline 은 지키는 Pod 를 만들면 어떻게 될까요?', '모드마다 위반을 막는지, 알리기만 하는지가 다릅니다.',
         ['Pod 는 만들어지고 restricted 위반 경고가 표시된다', 'Pod 가 거부되고 restricted 위반 오류가 표시된다', 'Pod 는 만들어지고 아무 메시지도 표시되지 않는다', 'Pod 가 거부되고 감사 로그에만 기록된다'], 0,
         'enforce 는 어기면 거부하고, warn 은 만들되 경고를 보여 주고, audit 은 만들되 감사 로그에 남깁니다. 이 Pod 는 baseline(enforce)은 지키므로 만들어지고, restricted(warn) 위반은 경고로 표시됩니다.')

b.choice('라벨을 바꿀 수 있는 사람', '이 실습에서 내 네임스페이스의 Pod Security 라벨을 `privileged` 로 바꿔 거부를 피할 수 없는 이유로 알맞은 것은?', '라벨은 Pod 가 아니라 네임스페이스에 붙습니다.',
         ['네임스페이스를 고칠 권한이 없고, 관리자만 바꿀 수 있다', 'Pod Security 라벨은 한 번 정하면 클러스터 관리자도 못 바꾼다', '라벨은 Pod 를 만들 때마다 자동으로 원래 값으로 돌아간다', 'privileged 라는 수준은 쿠버네티스에 존재하지 않는다'], 0,
         '수준은 네임스페이스 라벨이라 네임스페이스를 고칠 권한이 있어야 바꿉니다. 그래서 앱 개발자는 거부를 피하려 라벨을 바꾸기보다 Pod 설정을 고칩니다. 꼭 필요한 예외는 관리자가 별도 네임스페이스로 관리합니다.')

b.fill('경고 모드 라벨', '네임스페이스에 restricted 를 어긴 Pod 를 막지 않고 **만드는 사용자 화면에 경고 메시지를 보여 주도록** 거는 라벨의 키를 채우세요.', '세 모드 중 사용자에게 알리기만 하는 모드입니다.',
       'pod-security.kubernetes.io/{0}=restricted', ['warn', 'enforce', 'audit', 'level'], [0],
       '`warn` 은 경고만, `enforce` 는 거부, `audit` 은 감사 로그 기록입니다. `level` 은 없는 모드입니다.')

b.order('네임스페이스를 restricted 로 조이기', '운영 중인 네임스페이스를 baseline 에서 restricted 로 올리려 합니다. **서비스를 멈추지 않도록 먼저 알아보고 고친 뒤 강제하는** 순서로 놓으세요.', '바로 강제하면 고치지 못한 앱의 새 Pod 가 거부됩니다.',
        ['enforce 를 restricted 로 올린다', 'warn 을 restricted 로 걸어 둔다', '앱의 securityContext 를 고쳐 다시 배포한다', '배포·재시작 때 나오는 경고로 고칠 곳을 모은다'], [1, 3, 2, 0],
        'warn 을 먼저 걸어 경고로 고칠 곳을 모으고, 앱을 고쳐 경고가 없어진 것을 확인한 뒤 enforce 를 올립니다. `kubectl label --dry-run=server` 로 기존 Pod 가 어길지 미리 볼 수도 있습니다.')

if __name__ == '__main__':
    preview(b)
