-- 세트 646. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set646.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 646, 'Pod 등급·볼륨 권한·시작 훅·root 금지·NetworkPolicy 손연습: QoS 등급, fsGroup, 시작 실패 고치기, postStart, egress 와 DNS, 네임스페이스와 Pod 를 함께 고르기', 'Pod 를 안전하고 예측 가능하게 돌리는 설정을 직접 만져 봅니다. 자원 설정에 따라 정해지는 QoS 등급 읽고 만들기, 볼륨의 그룹 권한을 정하는 fsGroup, root 금지(runAsNonRoot)로 시작하지 못하는 Pod 고치기, 컨테이너가 시작된 직후 실행되는 postStart 훅, 나가는 접속을 제한하면서 이름 조회(DNS)는 열어 두는 NetworkPolicy, 다른 네임스페이스의 특정 Pod 만 허용하는 정책을 씁니다. 실습은 `$NS` 네임스페이스에서 합니다.', 'k8s', 'k8s'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 646);
UPDATE quest_set SET display_order = 242, unit_id = (SELECT id FROM unit WHERE id = 61), icon = '🔄' WHERE id = 646;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 646, 1, 'Pod 의 QoS 등급 읽기', 'Pod `q-a`, `q-b`, `q-c` 는 자원 설정이 서로 다릅니다. 노드의 자원이 모자랄 때 쿠버네티스는 Pod 의 **QoS 등급**으로 쫓아낼 순서를 정하고, 가장 늦게 쫓아내는 등급이 `Guaranteed` 입니다. 다음을 저장하세요.

- 등급이 `Guaranteed` 인 Pod 의 이름 → `/tmp/last.txt` (이름만)
- 등급이 `Guaranteed` 가 **아닌** Pod 의 개수 → `/tmp/other.txt` (숫자만)', '등급은 Pod 의 status 에 이미 계산되어 있습니다. 세 Pod 의 이름과 등급을 표로 나란히 보면 편합니다.', 'kubectl get pod q-a q-b q-c -o custom-columns=NAME:.metadata.name,QOS:.status.qosClass
kubectl get pod q-a q-b q-c -o custom-columns=NAME:.metadata.name,QOS:.status.qosClass --no-headers | grep Guaranteed | cut -d'' '' -f1 > /tmp/last.txt
kubectl get pod q-a q-b q-c -o custom-columns=NAME:.metadata.name,QOS:.status.qosClass --no-headers | grep -v Guaranteed | wc -l > /tmp/other.txt
cat /tmp/last.txt /tmp/other.txt

# 모든 컨테이너의 cpu·memory 가 requests=limits 면 Guaranteed, 일부만 있으면 Burstable, 하나도 없으면 BestEffort(이 실습 네임스페이스는 기본값이 채워져 BestEffort 가 나오지 않는다)', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete pod q-a q-b q-c steady shared locked hooked -n \\"$NS\\" --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; kubectl delete networkpolicy api-egress db-in web-in -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1\\ncat > /tmp/qos.yaml <<''EOF''\\napiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: q-a\\nspec:\\n  containers:\\n  - name: c\\n    image: busybox\\n    command: [\\"sh\\", \\"-c\\", \\"sleep 3600\\"]\\n---\\napiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: q-b\\nspec:\\n  containers:\\n  - name: c\\n    image: busybox\\n    command: [\\"sh\\", \\"-c\\", \\"sleep 3600\\"]\\n    resources:\\n      requests: {cpu: 50m}\\n---\\napiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: q-c\\nspec:\\n  containers:\\n  - name: c\\n    image: busybox\\n    command: [\\"sh\\", \\"-c\\", \\"sleep 3600\\"]\\n    resources:\\n      requests: {cpu: 50m, memory: 32Mi}\\n      limits: {cpu: 50m, memory: 32Mi}\\nEOF\\nkubectl apply -n \\"$NS\\" -f /tmp/qos.yaml >/dev/null 2>&1\\nfor i in $(seq 1 20); do [ \\"$(kubectl get pod q-a q-b q-c -n \\"$NS\\" -o jsonpath=''{.items[*].status.qosClass}'' 2>/dev/null | wc -w)\\" -ge 3 ] && break; sleep 1; done\\ntrue"]', '["sh", "-c", "( [ \\"$(cat /tmp/last.txt | tr -d \\"[:space:]\\")\\" = q-c ] && [ \\"$(kubectl get pod q-c -n \\"$NS\\" -o jsonpath=''{.status.qosClass}'' 2>/dev/null)\\" = Guaranteed ] ) && ( [ \\"$(cat /tmp/other.txt | tr -d \\"[:space:]\\")\\" = 2 ] && [ \\"$(kubectl get pod q-a -n \\"$NS\\" -o jsonpath=''{.status.qosClass}'' 2>/dev/null)\\" != Guaranteed ] && [ \\"$(kubectl get pod q-b -n \\"$NS\\" -o jsonpath=''{.status.qosClass}'' 2>/dev/null)\\" != Guaranteed ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "Guaranteed 인 Pod 를 골랐다", "cmd": ["sh", "-c", "[ \\"$(cat /tmp/last.txt | tr -d \\"[:space:]\\")\\" = q-c ] && [ \\"$(kubectl get pod q-c -n \\"$NS\\" -o jsonpath=''{.status.qosClass}'' 2>/dev/null)\\" = Guaranteed ]"]}, {"label": "나머지 개수가 맞다", "cmd": ["sh", "-c", "[ \\"$(cat /tmp/other.txt | tr -d \\"[:space:]\\")\\" = 2 ] && [ \\"$(kubectl get pod q-a -n \\"$NS\\" -o jsonpath=''{.status.qosClass}'' 2>/dev/null)\\" != Guaranteed ] && [ \\"$(kubectl get pod q-b -n \\"$NS\\" -o jsonpath=''{.status.qosClass}'' 2>/dev/null)\\" != Guaranteed ]"]}]', '[{"title": "Pod QoS 등급", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/"}, {"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "컨테이너 라이프사이클 훅", "url": "https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 646 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 646, 2, '바깥 대역은 허용하되 일부는 빼기: ipBlock', 'NetworkPolicy `web-in` 을 만드세요.

- 적용 대상: 라벨 `app=web` 인 Pod, 종류는 **Ingress 만**
- 허용: 대역 `198.51.100.0/24` 에서 오는 TCP **8080**
- 단, 그 대역 안의 `198.51.100.128/25` 는 **제외**

(예시용 문서 대역입니다. 이 환경에서 트래픽이 실제로 막히는지는 채점하지 않고 정책의 내용을 봅니다)', '클러스터 밖 주소는 Pod 라벨로 고를 수 없습니다. 주소 대역을 고르는 선택자가 따로 있고, 그 안에서 빼는 방법도 같은 선택자에 있습니다.', 'cat > /tmp/web-in.yaml <<''EOF''
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: web-in
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes:
  - Ingress
  ingress:
  - from:
    - ipBlock:
        cidr: 198.51.100.0/24
        except:
        - 198.51.100.128/25
    ports:
    - protocol: TCP
      port: 8080
EOF
kubectl apply -f /tmp/web-in.yaml
kubectl describe networkpolicy web-in

# ipBlock 은 클러스터 밖 주소(또는 노드·외부 IP)를 대역으로 고른다. except 는 cidr 안에서만 뺄 수 있다. Pod IP 는 자주 바뀌므로 Pod 에는 ipBlock 대신 라벨 선택자를 쓴다', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete pod q-a q-b q-c steady shared locked hooked -n \\"$NS\\" --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; kubectl delete networkpolicy api-egress db-in web-in -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1\\ntrue"]', '["sh", "-c", "( [ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.podSelector.matchLabels.app}'' 2>/dev/null)\\" = web ] && [ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.policyTypes[*]}'' 2>/dev/null)\\" = Ingress ] ) && ( [ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{range .spec.ingress[*].from[*]}x{end}'' 2>/dev/null)\\" = x ] && [ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].ipBlock.cidr}'' 2>/dev/null)\\" = 198.51.100.0/24 ] ) && ( [ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].ipBlock.except[*]}'' 2>/dev/null)\\" = 198.51.100.128/25 ] ) && ( [ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[*].ports[*].port}'' 2>/dev/null)\\" = 8080 ] && [ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[*].ports[*].protocol}'' 2>/dev/null)\\" = TCP ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "app=web 에 들어오는 방향만 다룬다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.podSelector.matchLabels.app}'' 2>/dev/null)\\" = web ] && [ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.policyTypes[*]}'' 2>/dev/null)\\" = Ingress ]"]}, {"label": "허용 대상이 대역 하나다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{range .spec.ingress[*].from[*]}x{end}'' 2>/dev/null)\\" = x ] && [ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].ipBlock.cidr}'' 2>/dev/null)\\" = 198.51.100.0/24 ]"]}, {"label": "일부 대역을 제외했다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].ipBlock.except[*]}'' 2>/dev/null)\\" = 198.51.100.128/25 ]"]}, {"label": "TCP 8080 만 허용한다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[*].ports[*].port}'' 2>/dev/null)\\" = 8080 ] && [ \\"$(kubectl get networkpolicy web-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[*].ports[*].protocol}'' 2>/dev/null)\\" = TCP ]"]}]', '[{"title": "Pod QoS 등급", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/"}, {"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "컨테이너 라이프사이클 훅", "url": "https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 646 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 646, 3, '볼륨의 그룹을 정하기: fsGroup', '`/tmp/shared.yaml` 의 Pod `shared` 는 사용자 번호 1000 으로 돌며 `/data` 에 빈 볼륨(emptyDir)을 붙입니다. 이대로는 `/data` 의 그룹이 root(0) 입니다. 팀의 그룹 번호 **2000** 이 이 볼륨을 쓸 수 있도록 `/tmp/shared.yaml` 을 고쳐 Pod 를 만들어 **Ready** 로 만드세요. 그룹이 실제로 2000 이어야 합니다.', '볼륨 소유 그룹은 Pod 수준의 securityContext 에 정하는 필드가 따로 있습니다. 이미지·명령은 그대로 두세요.', 'sed -i ''s/runAsUser: 1000/runAsUser: 1000\\n    fsGroup: 2000/'' /tmp/shared.yaml
cat /tmp/shared.yaml
kubectl apply -f /tmp/shared.yaml
kubectl wait --for=condition=ready pod/shared --timeout=120s
kubectl exec shared -- sh -c ''ls -ld /data; id''

# fsGroup 이 있으면 마운트한 볼륨의 그룹이 그 번호가 되고 컨테이너 프로세스에 그 보조 그룹이 붙는다. 같은 볼륨을 여러 사용자가 나눠 쓸 때 쓴다', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete pod q-a q-b q-c steady shared locked hooked -n \\"$NS\\" --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; kubectl delete networkpolicy api-egress db-in web-in -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1\\ncat > /tmp/shared.yaml <<''EOF''\\napiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: shared\\nspec:\\n  securityContext:\\n    runAsUser: 1000\\n  containers:\\n  - name: app\\n    image: busybox\\n    command: [\\"sh\\", \\"-c\\", \\"sleep 3600\\"]\\n    volumeMounts:\\n    - name: data\\n      mountPath: /data\\n  volumes:\\n  - name: data\\n    emptyDir: {}\\nEOF\\ntrue"]', '["sh", "-c", "( [ \\"$(kubectl get pod shared -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ] ) && ( [ \\"$(kubectl get pod shared -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].image}'' 2>/dev/null)\\" = busybox ] && [ \\"$(kubectl exec shared -n \\"$NS\\" -- id -u 2>/dev/null)\\" = 1000 ] ) && ( [ \\"$(kubectl exec shared -n \\"$NS\\" -- stat -c %g /data 2>/dev/null)\\" = 2000 ] ) && ( kubectl exec shared -n \\"$NS\\" -- id -G 2>/dev/null | tr \\" \\" \\"\\\\n\\" | grep -qx 2000 )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "Pod 가 Ready 다", "cmd": ["sh", "-c", "[ \\"$(kubectl get pod shared -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ]"]}, {"label": "이미지는 그대로고 사용자 1000 으로 돈다", "cmd": ["sh", "-c", "[ \\"$(kubectl get pod shared -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].image}'' 2>/dev/null)\\" = busybox ] && [ \\"$(kubectl exec shared -n \\"$NS\\" -- id -u 2>/dev/null)\\" = 1000 ]"]}, {"label": "볼륨의 그룹이 2000 이다", "cmd": ["sh", "-c", "[ \\"$(kubectl exec shared -n \\"$NS\\" -- stat -c %g /data 2>/dev/null)\\" = 2000 ]"]}, {"label": "프로세스에 그 그룹이 붙었다", "cmd": ["sh", "-c", "kubectl exec shared -n \\"$NS\\" -- id -G 2>/dev/null | tr \\" \\" \\"\\\\n\\" | grep -qx 2000"]}]', '[{"title": "Pod QoS 등급", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/"}, {"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "컨테이너 라이프사이클 훅", "url": "https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 646 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 646, 4, 'root 금지인데 시작하지 못하는 Pod', 'Pod `locked` 는 `runAsNonRoot: true` 인데 시작하지 못합니다. 두 가지를 하세요.

1. 컨테이너가 기다리는 이유(Waiting 의 reason 단어)를 `/tmp/reason.txt` 에 저장
2. 원인을 고쳐 Pod `locked` 를 **Ready** 로 만들기. `runAsNonRoot: true` 는 그대로 두고, **루트가 아닌 사용자 번호 1000** 으로 실행하세요. (`/tmp/locked.yaml` 이 처음 정의입니다)', 'describe 나 status 의 containerStatuses 에서 Waiting 이유를 읽으세요. Pod 의 컨테이너 설정은 만든 뒤에 바꿀 수 없으니 지우고 다시 만들어야 합니다.', 'kubectl get pod locked
kubectl get pod locked -o jsonpath=''{.status.containerStatuses[0].state.waiting.reason}'' > /tmp/reason.txt
kubectl describe pod locked | grep -i -A2 ''runAsNonRoot''
kubectl delete pod locked --grace-period=1
sed -i ''s/runAsNonRoot: true/runAsNonRoot: true\\n      runAsUser: 1000/'' /tmp/locked.yaml
kubectl apply -f /tmp/locked.yaml
kubectl wait --for=condition=ready pod/locked --timeout=120s

# 이미지가 root 로 돌도록 정의돼 있고 사용자 번호를 정하지 않으면 kubelet 이 시작을 거부한다(CreateContainerConfigError). 번호를 정해 주면 통과한다', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete pod q-a q-b q-c steady shared locked hooked -n \\"$NS\\" --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; kubectl delete networkpolicy api-egress db-in web-in -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1\\ncat > /tmp/locked.yaml <<''EOF''\\napiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: locked\\nspec:\\n  containers:\\n  - name: app\\n    image: busybox\\n    command: [\\"sh\\", \\"-c\\", \\"sleep 3600\\"]\\n    securityContext:\\n      runAsNonRoot: true\\nEOF\\nkubectl apply -n \\"$NS\\" -f /tmp/locked.yaml >/dev/null 2>&1\\nfor i in $(seq 1 40); do kubectl get pod locked -n \\"$NS\\" -o jsonpath=''{.status.containerStatuses[0].state.waiting.reason}'' 2>/dev/null | grep -q CreateContainerConfigError && break; sleep 1; done\\ntrue"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:]\\" < /tmp/reason.txt)\\" = CreateContainerConfigError ] ) && ( [ \\"$(kubectl get pod locked -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ] ) && ( [ \\"$(kubectl get pod locked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].securityContext.runAsNonRoot}'' 2>/dev/null)\\" = true ] ) && ( [ \\"$(kubectl exec locked -n \\"$NS\\" -- id -u 2>/dev/null)\\" = 1000 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "이유를 저장했다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /tmp/reason.txt)\\" = CreateContainerConfigError ]"]}, {"label": "Pod 가 Ready 다", "cmd": ["sh", "-c", "[ \\"$(kubectl get pod locked -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ]"]}, {"label": "루트 금지가 그대로 걸려 있다", "cmd": ["sh", "-c", "[ \\"$(kubectl get pod locked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].securityContext.runAsNonRoot}'' 2>/dev/null)\\" = true ]"]}, {"label": "실제로 루트가 아닌 번호 1000 으로 돈다", "cmd": ["sh", "-c", "[ \\"$(kubectl exec locked -n \\"$NS\\" -- id -u 2>/dev/null)\\" = 1000 ]"]}]', '[{"title": "Pod QoS 등급", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/"}, {"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "컨테이너 라이프사이클 훅", "url": "https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 646 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 646, 5, '시작 훅이 실패해 계속 죽는 Pod', 'Pod `hooked` 가 계속 재시작됩니다. 컨테이너가 시작된 직후 실행하는 훅(`postStart`)이 실패하고 있습니다. 두 가지를 하세요.

1. 이 Pod 에서 훅이 실패했다고 알리는 **이벤트의 Reason** 을 `/tmp/reason.txt` 에 저장
2. 훅이 성공하도록 `/tmp/hooked.yaml`(처음 정의)을 고쳐 Pod 를 다시 만들어 **재시작 없이 Ready** 로 만들기. 훅은 그대로 두고 **컨테이너 안에 `/data/cache` 디렉터리를 만드는 일**을 하게 하세요. 메인 명령은 그대로입니다.', '이벤트는 describe 나 events 조회로 봅니다. 훅의 명령이 왜 실패했는지는 그 명령을 직접 읽어 보면 알 수 있습니다. 훅 설정은 만든 뒤에는 바꿀 수 없습니다.', 'kubectl get events --field-selector involvedObject.name=hooked
kubectl get events --field-selector involvedObject.name=hooked,type=Warning | grep -o FailedPostStartHook | head -1 > /tmp/reason.txt
sed -i ''s#mkdir /data/cache#mkdir -p /data/cache#'' /tmp/hooked.yaml
kubectl delete pod hooked --grace-period=1
kubectl apply -f /tmp/hooked.yaml
kubectl wait --for=condition=ready pod/hooked --timeout=120s
kubectl exec hooked -- ls -d /data/cache

# 이미지에 /data 가 없어 mkdir 이 실패한다(-p 로 부모까지 만든다). 훅이 실패하면 컨테이너가 죽고 재시작 정책에 따라 다시 시작하다 CrashLoopBackOff 가 된다. 이벤트에 FailedPostStartHook 이 남는다', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete pod q-a q-b q-c steady shared locked hooked -n \\"$NS\\" --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; kubectl delete networkpolicy api-egress db-in web-in -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1\\ncat > /tmp/hooked.yaml <<''EOF''\\napiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: hooked\\nspec:\\n  containers:\\n  - name: app\\n    image: busybox\\n    command: [\\"sh\\", \\"-c\\", \\"sleep 3600\\"]\\n    lifecycle:\\n      postStart:\\n        exec:\\n          command: [\\"sh\\", \\"-c\\", \\"mkdir /data/cache\\"]\\nEOF\\nkubectl apply -n \\"$NS\\" -f /tmp/hooked.yaml >/dev/null 2>&1\\nfor i in $(seq 1 60); do kubectl get events -n \\"$NS\\" --field-selector involvedObject.name=hooked,reason=FailedPostStartHook -o name 2>/dev/null | grep -q . && break; sleep 1; done\\ntrue"]', '["sh", "-c", "( [ \\"$(cat /tmp/reason.txt | tr -d \\"[:space:]\\")\\" = FailedPostStartHook ] ) && ( [ \\"$(kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ] ) && ( [ \\"$(kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.status.containerStatuses[0].restartCount}'' 2>/dev/null)\\" = 0 ] ) && ( kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].lifecycle.postStart.exec.command[*]}'' 2>/dev/null | grep mkdir | grep -q /data/cache ) && ( ! kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].lifecycle.postStart.exec.command[*]}'' 2>/dev/null | grep -Eq \\"echo|true|#\\" ) && ( kubectl exec hooked -n \\"$NS\\" -- test -d /data/cache 2>/dev/null ) && ( [ \\"$(kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].image}'' 2>/dev/null)\\" = busybox ] && { kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].command[*]}'' 2>/dev/null; kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].args[*]}'' 2>/dev/null; } | tr \\"\\\\n\\" \\" \\" | grep -q \\"sleep.*3600\\" )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "이벤트 Reason 을 저장했다", "cmd": ["sh", "-c", "[ \\"$(cat /tmp/reason.txt | tr -d \\"[:space:]\\")\\" = FailedPostStartHook ]"]}, {"label": "Pod 가 Ready 다", "cmd": ["sh", "-c", "[ \\"$(kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ]"]}, {"label": "재시작 없이 돈다", "cmd": ["sh", "-c", "[ \\"$(kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.status.containerStatuses[0].restartCount}'' 2>/dev/null)\\" = 0 ]"]}, {"label": "시작 훅이 디렉터리를 만든다", "cmd": ["sh", "-c", "kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].lifecycle.postStart.exec.command[*]}'' 2>/dev/null | grep mkdir | grep -q /data/cache"]}, {"label": "훅이 다른 말로 속이지 않는다", "cmd": ["sh", "-c", "! kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].lifecycle.postStart.exec.command[*]}'' 2>/dev/null | grep -Eq \\"echo|true|#\\""]}, {"label": "디렉터리가 있다", "cmd": ["sh", "-c", "kubectl exec hooked -n \\"$NS\\" -- test -d /data/cache 2>/dev/null"]}, {"label": "이미지와 메인 명령은 그대로다", "cmd": ["sh", "-c", "[ \\"$(kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].image}'' 2>/dev/null)\\" = busybox ] && { kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].command[*]}'' 2>/dev/null; kubectl get pod hooked -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].args[*]}'' 2>/dev/null; } | tr \\"\\\\n\\" \\" \\" | grep -q \\"sleep.*3600\\""]}]', '[{"title": "Pod QoS 등급", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/"}, {"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "컨테이너 라이프사이클 훅", "url": "https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 646 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 646, 6, '나가는 접속은 막고 이름 조회만 열기', '라벨 `app=api` 인 Pod 가 **정해진 곳으로만** 나가게 하려 합니다. NetworkPolicy `api-egress` 를 만드세요.

- 적용 대상: 라벨 `app=api` 인 Pod
- 종류(policyTypes): **Egress 만**
- 허용: 라벨 `app=db` 인 Pod 의 TCP **5432**
- 허용: 이름 조회(DNS)를 위한 **53** 포트, **UDP 와 TCP 둘 다** (목적지는 제한하지 않음)

(이 환경에서 트래픽이 실제로 막히는지는 채점하지 않고, 정책의 내용을 봅니다)', 'egress 규칙은 목적지(to)와 포트(ports)의 묶음입니다. 목적지를 생략한 규칙은 모든 곳을 뜻하므로, 포트를 꼭 함께 적어야 합니다. 규칙 두 개를 쓰세요.', 'cat > /tmp/np.yaml <<''EOF''
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-egress
spec:
  podSelector:
    matchLabels:
      app: api
  policyTypes:
  - Egress
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: db
    ports:
    - protocol: TCP
      port: 5432
  - ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
EOF
kubectl apply -f /tmp/np.yaml
kubectl describe networkpolicy api-egress

# Egress 를 선택한 Pod 는 허용된 곳으로만 나간다. DNS(53)를 안 열면 이름으로 접속하는 앱이 db 에 닿기 전에 이름 조회에서 막힌다', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete pod q-a q-b q-c steady shared locked hooked -n \\"$NS\\" --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; kubectl delete networkpolicy api-egress db-in web-in -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1\\ntrue"]', '["sh", "-c", "( [ \\"$(kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{.spec.podSelector.matchLabels.app}'' 2>/dev/null)\\" = api ] ) && ( [ \\"$(kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{.spec.policyTypes[*]}'' 2>/dev/null)\\" = Egress ] ) && ( kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{range .spec.egress[*]}{.to}|{.ports[*].port}{\\"\\\\n\\"}{end}'' 2>/dev/null | awk -F\\"|\\" ''$1 ~ /\\"db\\"/ && $2 ~ /(^| )5432( |$)/{f=1} END{exit !f}'' && ! kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{.spec.egress[*].ports[?(@.port==5432)].protocol}'' 2>/dev/null | grep -Eq \\"UDP|SCTP\\" ) && ( [ \\"$(kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{.spec.egress[*].ports[?(@.port==53)].protocol}'' 2>/dev/null | tr \\" \\" \\"\\\\n\\" | sort | tr \\"\\\\n\\" \\" \\")\\" = \\"TCP UDP \\" ] ) && ( kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{range .spec.egress[*]}{.to}|{.ports[*].port}{\\"\\\\n\\"}{end}'' 2>/dev/null | awk -F\\"|\\" ''$1==\\"\\" && $2 ~ /(^| )53( |$)/{f=1} END{exit !f}'' ) && ( [ \\"$(kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{.spec.egress[*].ports[*].port}'' 2>/dev/null | tr \\" \\" \\"\\\\n\\" | sort -u | tr \\"\\\\n\\" \\" \\")\\" = \\"53 5432 \\" ] && ! kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{range .spec.egress[*]}{.ports[0].port}{\\"\\\\n\\"}{end}'' 2>/dev/null | grep -q \\"^$\\" )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "정책이 있고 app=api 를 고른다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{.spec.podSelector.matchLabels.app}'' 2>/dev/null)\\" = api ]"]}, {"label": "나가는 방향만 다룬다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{.spec.policyTypes[*]}'' 2>/dev/null)\\" = Egress ]"]}, {"label": "db Pod 의 5432 를 TCP 로 허용한다", "cmd": ["sh", "-c", "kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{range .spec.egress[*]}{.to}|{.ports[*].port}{\\"\\\\n\\"}{end}'' 2>/dev/null | awk -F\\"|\\" ''$1 ~ /\\"db\\"/ && $2 ~ /(^| )5432( |$)/{f=1} END{exit !f}'' && ! kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{.spec.egress[*].ports[?(@.port==5432)].protocol}'' 2>/dev/null | grep -Eq \\"UDP|SCTP\\""]}, {"label": "이름 조회 포트를 UDP·TCP 로 연다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{.spec.egress[*].ports[?(@.port==53)].protocol}'' 2>/dev/null | tr \\" \\" \\"\\\\n\\" | sort | tr \\"\\\\n\\" \\" \\")\\" = \\"TCP UDP \\" ]"]}, {"label": "이름 조회 규칙은 목적지를 제한하지 않는다", "cmd": ["sh", "-c", "kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{range .spec.egress[*]}{.to}|{.ports[*].port}{\\"\\\\n\\"}{end}'' 2>/dev/null | awk -F\\"|\\" ''$1==\\"\\" && $2 ~ /(^| )53( |$)/{f=1} END{exit !f}''"]}, {"label": "포트 없이 모두 여는 규칙이 없다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{.spec.egress[*].ports[*].port}'' 2>/dev/null | tr \\" \\" \\"\\\\n\\" | sort -u | tr \\"\\\\n\\" \\" \\")\\" = \\"53 5432 \\" ] && ! kubectl get networkpolicy api-egress -n \\"$NS\\" -o jsonpath=''{range .spec.egress[*]}{.ports[0].port}{\\"\\\\n\\"}{end}'' 2>/dev/null | grep -q \\"^$\\""]}]', '[{"title": "Pod QoS 등급", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/"}, {"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "컨테이너 라이프사이클 훅", "url": "https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 646 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 646, 7, '다른 네임스페이스의 특정 Pod 만 들어오게', 'NetworkPolicy `db-in` 을 만드세요.

- 적용 대상: 라벨 `app=db` 인 Pod, 종류는 **Ingress 만**
- 허용: **네임스페이스 `staging` 안의, 라벨 `app=api` 인 Pod** 에서 오는 TCP **5432**

"staging 의 모든 Pod 와 어디서든 app=api" 가 아니라, **두 조건을 모두 만족하는 Pod** 만 들어와야 합니다. 네임스페이스는 이미 붙어 있는 이름 라벨(`kubernetes.io/metadata.name`)로 고르세요.', 'from 의 항목을 어떻게 나누느냐에 따라 조건이 합쳐지는 방식이 달라집니다. 두 조건이 모두 필요한 경우를 생각해 보세요.', 'cat > /tmp/db-in.yaml <<''EOF''
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: db-in
spec:
  podSelector:
    matchLabels:
      app: db
  policyTypes:
  - Ingress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: staging
      podSelector:
        matchLabels:
          app: api
    ports:
    - protocol: TCP
      port: 5432
EOF
kubectl apply -f /tmp/db-in.yaml
kubectl describe networkpolicy db-in

# ''- namespaceSelector'' 와 ''  podSelector'' 가 같은 항목이면 AND. ''- namespaceSelector'' 다음 줄에 ''- podSelector'' 로 나누면 OR 이 되어 훨씬 넓게 열린다', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete pod q-a q-b q-c steady shared locked hooked -n \\"$NS\\" --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; kubectl delete networkpolicy api-egress db-in web-in -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1\\ntrue"]', '["sh", "-c", "( [ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.podSelector.matchLabels.app}'' 2>/dev/null)\\" = db ] && [ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.policyTypes[*]}'' 2>/dev/null)\\" = Ingress ] ) && ( [ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{range .spec.ingress[*].from[*]}x{end}'' 2>/dev/null)\\" = x ] ) && ( [ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].namespaceSelector.matchLabels.kubernetes\\\\.io/metadata\\\\.name}'' 2>/dev/null)\\" = staging ] ) && ( [ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].podSelector.matchLabels.app}'' 2>/dev/null)\\" = api ] ) && ( [ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[*].ports[*].port}'' 2>/dev/null)\\" = 5432 ] && [ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[*].ports[*].protocol}'' 2>/dev/null)\\" = TCP ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "app=db 에 들어오는 방향만 다룬다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.podSelector.matchLabels.app}'' 2>/dev/null)\\" = db ] && [ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.policyTypes[*]}'' 2>/dev/null)\\" = Ingress ]"]}, {"label": "허용 대상이 한 항목이다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{range .spec.ingress[*].from[*]}x{end}'' 2>/dev/null)\\" = x ]"]}, {"label": "그 항목이 staging 네임스페이스를 고른다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].namespaceSelector.matchLabels.kubernetes\\\\.io/metadata\\\\.name}'' 2>/dev/null)\\" = staging ]"]}, {"label": "같은 항목이 app=api Pod 를 고른다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].podSelector.matchLabels.app}'' 2>/dev/null)\\" = api ]"]}, {"label": "TCP 5432 포트만 허용한다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[*].ports[*].port}'' 2>/dev/null)\\" = 5432 ] && [ \\"$(kubectl get networkpolicy db-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[*].ports[*].protocol}'' 2>/dev/null)\\" = TCP ]"]}]', '[{"title": "Pod QoS 등급", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/"}, {"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "컨테이너 라이프사이클 훅", "url": "https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 646 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 646, 8, 'QoS 등급이 정해지는 기준', 'Pod 의 컨테이너 하나가 `requests: {cpu: 100m}` 만 적고 limits 는 없습니다. 이 Pod 의 QoS 등급은?', '자원 설정이 하나도 없는 경우와 모든 값이 같은 경우 사이의 등급입니다.', NULL, NULL, '[]', 'choice', '["Burstable", "BestEffort", "Guaranteed", "Critical"]', 0, 'requests 나 limits 가 일부만 있으면 Burstable 입니다. 설정이 전혀 없으면 BestEffort, 모든 컨테이너의 cpu·memory 가 requests=limits 면 Guaranteed 입니다. 자원이 모자라면 BestEffort 부터 쫓겨납니다. (이 실습 네임스페이스는 기본값이 채워져 BestEffort 가 나오지 않습니다.)', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 646 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 646, 9, 'fsGroup 이 하는 일', 'Pod securityContext 의 `fsGroup: 2000` 이 하는 일로 맞는 것은?', '사용자 번호(runAsUser)가 아니라 볼륨과 관련된 설정입니다.', NULL, NULL, '[]', 'choice', '["컨테이너 프로세스의 사용자 번호를 2000 으로 바꾼다", "노드의 파일 시스템 전체를 그룹 2000 소유로 바꾼다", "Pod 를 그룹 번호 2000 인 노드에서만 실행한다", "마운트한 볼륨의 그룹을 2000 으로 맞추고 프로세스에 그 보조 그룹을 붙인다"]', 3, 'fsGroup 은 볼륨 소유 그룹과 프로세스의 보조 그룹을 정합니다. 사용자 번호는 runAsUser, 프로세스의 기본 그룹은 runAsGroup 이 정하고, 노드 배치와는 상관없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 646 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 646, 10, '두 조건을 모두 만족', '`from` 아래에 네임스페이스와 Pod 를 **둘 다 만족하는** 대상만 허용하려 합니다. 빈칸 줄에 알맞은 줄을 채우세요.', '같은 항목 안에 두 선택자를 함께 쓰면 AND 입니다. 들여쓰기가 맞는 줄을 고르세요.', NULL, NULL, '[]', 'fill', '["podSelector", "ipBlock", "namespaceSelector", "matchLabels"]', NULL, '`- namespaceSelector` 와 같은 항목(대시 없이 같은 들여쓰기)에 `podSelector` 를 쓰면 AND 입니다. 같은 키(`namespaceSelector`)를 두 번 쓸 수는 없고, `ipBlock` 은 다른 선택자와 한 항목에 함께 쓸 수 없습니다. 항목을 나누어(`- podSelector`) 쓰면 OR 이 되어 훨씬 넓게 열립니다.', '[0]', 'from:
- namespaceSelector:
    matchLabels:
      team: web
  {0}:
    matchLabels:
      app: api', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 646 AND order_index = 10);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 646, 11, 'root 금지로 시작하지 못하는 Pod 를 고치는 순서', '`runAsNonRoot: true` 인 Pod 가 시작하지 못합니다. 먼저 Pod 목록에서 증상을 보고, 이어서 상세 이벤트로 원인을 읽은 뒤, 고치는 순서로 놓으세요.', '증상 확인, 원인 읽기, 수정, 반영의 흐름을 생각해 보세요.', NULL, NULL, '[]', 'order', '["Pod 를 지우고 고친 YAML 로 다시 만든다", "kubectl get pod 로 STATUS 가 CreateContainerConfigError 인 것을 본다", "describe 의 이벤트에서 root 로 돌 이미지라 거부된 것을 읽는다", "YAML 에 runAsUser 로 0 이 아닌 사용자 번호를 추가한다"]', NULL, '증상을 보고, 이벤트로 원인을 확인하고, YAML 에 사용자 번호를 추가한 뒤, Pod 의 컨테이너 설정은 바꿀 수 없으니 지우고 다시 만듭니다.', '[1, 2, 3, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 646 AND order_index = 11);
