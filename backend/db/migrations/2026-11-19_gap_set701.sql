-- 세트 701. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set701.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 701, 'Pod 수명주기·보안·네트워크 정책 손연습 3: 보조 그룹으로 파일 읽기, 거부된 sysctl, 대상·수명이 정해진 토큰, 내려가는 Pod 의 엔드포인트, 정책 걸림 읽기, 포트 이름 허용, 끝나지 않는 Job', 'Pod 를 안전하게 돌리고 깔끔하게 끝내는 일을 직접 해 봅니다. 그룹으로만 열린 파일을 root 없이 읽게 만들기, PodSecurity 가 거부하는 sysctl 가려내기, 특정 서비스용으로 대상과 수명이 정해진 서비스 어카운트 토큰 받아 내용 읽기, 지우는 중인 Pod 가 서비스 엔드포인트에서 어떻게 보이는지 읽기, 여러 NetworkPolicy 중 Pod 에 걸리는 것 가려내기, 숫자 대신 포트 이름으로 접속 허용하기, 사이드카 때문에 끝나지 않는 Job 고치기를 합니다. 실습은 `$NS` 네임스페이스에서 합니다.', 'k8s', 'k8s'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 701);
UPDATE quest_set SET display_order = 90, unit_id = (SELECT id FROM unit WHERE id = 61), icon = '🧱' WHERE id = 701;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 701, 1, '그룹으로만 열린 파일 읽기', '`/tmp/reader.yaml` 로 Pod `reader` 가 만들어져 있습니다. 준비 컨테이너(`prep`)가 `/data/report.txt` 를 만들고 소유 그룹과 권한을 정해 둡니다. 앱 컨테이너(`app`)는 일반 사용자(1001, 기본 그룹 2002)로 돌며 `/data/report.txt` 를 **읽으려 하면 Permission denied** 가 납니다. (Pod 가 뜬 뒤 확인해 보세요)

다음 조건을 지키며 앱 컨테이너가 파일을 읽을 수 있게 고치세요.
- 파일의 소유 그룹과 권한은 **준비 컨테이너가 정한 그대로** 둔다 (권한을 풀어 주는 것은 안 됨)
- 앱 컨테이너를 root 로 돌리지 않는다

고친 Pod 는 이름이 `reader` 로 Ready 여야 합니다.', '`kubectl exec reader -c app -- ls -ln /data` 로 파일의 그룹 번호를 보세요. 프로세스가 가진 그룹은 securityContext 로 정합니다. Pod 의 securityContext 는 만든 뒤에는 바꿀 수 없습니다.', 'kubectl wait --for=condition=ready pod/reader -n $NS --timeout=120s
kubectl exec reader -n $NS -c app -- ls -ln /data
kubectl exec reader -n $NS -c app -- id
kubectl delete pod reader -n $NS --grace-period=1
cat > /tmp/reader.yaml <<''EOF''
apiVersion: v1
kind: Pod
metadata:
  name: reader
spec:
  securityContext:
    runAsUser: 1001
    runAsGroup: 2002
    supplementalGroups: [4004]
  initContainers:
  - name: prep
    image: busybox
    securityContext:
      runAsUser: 0
      runAsGroup: 0
    command: ["sh", "-c", "echo quarterly-report-ok > /data/report.txt && chown 0:4004 /data/report.txt && chmod 640 /data/report.txt"]
    volumeMounts:
    - {name: data, mountPath: /data}
  containers:
  - name: app
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
    volumeMounts:
    - {name: data, mountPath: /data}
  volumes:
  - name: data
    emptyDir: {}
EOF
kubectl apply -n $NS -f /tmp/reader.yaml
kubectl wait --for=condition=ready pod/reader -n $NS --timeout=120s
kubectl exec reader -n $NS -c app -- cat /data/report.txt

# 파일은 root:4004 에 640 이다. 앱의 사용자(1001)도 기본 그룹(2002)도 아니라 못 읽는다. supplementalGroups 로 프로세스에 그룹 4004 를 더해 주면 그룹 권한(r--)으로 읽힌다. Pod 의 securityContext 는 못 바꾸므로 지우고 다시 만든다', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete deployment web -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete job report -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete service web -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1; kubectl delete networkpolicy --all -n \\"$NS\\" --wait=false >/dev/null 2>&1; kubectl delete pod --all -n \\"$NS\\" --grace-period=1 --wait=false >/dev/null 2>&1; for i in $(seq 1 40); do [ \\"$(kubectl get pod -n \\"$NS\\" -o name 2>/dev/null | wc -l)\\" = 0 ] && break; sleep 1; done\\ncat > /tmp/reader.yaml <<''EOF''\\napiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: reader\\nspec:\\n  securityContext:\\n    runAsUser: 1001\\n    runAsGroup: 2002\\n  initContainers:\\n  - name: prep\\n    image: busybox\\n    securityContext:\\n      runAsUser: 0\\n      runAsGroup: 0\\n    command: [\\"sh\\", \\"-c\\", \\"echo quarterly-report-ok > /data/report.txt && chown 0:4004 /data/report.txt && chmod 640 /data/report.txt\\"]\\n    volumeMounts:\\n    - {name: data, mountPath: /data}\\n  containers:\\n  - name: app\\n    image: busybox\\n    command: [\\"sh\\", \\"-c\\", \\"sleep 3600\\"]\\n    volumeMounts:\\n    - {name: data, mountPath: /data}\\n  volumes:\\n  - name: data\\n    emptyDir: {}\\nEOF\\nkubectl apply -n \\"$NS\\" -f /tmp/reader.yaml >/dev/null 2>&1\\ntrue"]', '["sh", "-c", "( [ \\"$(kubectl get pod reader -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ] ) && ( u=\\"$(kubectl exec reader -n \\"$NS\\" -c app -- id -u 2>/dev/null)\\"; [ -n \\"$u\\" ] && [ \\"$u\\" != 0 ] ) && ( [ \\"$(kubectl exec reader -n \\"$NS\\" -c app -- stat -c \\"%a %g\\" /data/report.txt 2>/dev/null)\\" = \\"640 4004\\" ] ) && ( kubectl exec reader -n \\"$NS\\" -c app -- cat /data/report.txt 2>/dev/null | grep -q quarterly-report-ok )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "Pod 가 Ready 다", "cmd": ["sh", "-c", "[ \\"$(kubectl get pod reader -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ]"]}, {"label": "앱 컨테이너는 root 가 아니다", "cmd": ["sh", "-c", "u=\\"$(kubectl exec reader -n \\"$NS\\" -c app -- id -u 2>/dev/null)\\"; [ -n \\"$u\\" ] && [ \\"$u\\" != 0 ]"]}, {"label": "파일의 소유 그룹과 권한은 그대로다", "cmd": ["sh", "-c", "[ \\"$(kubectl exec reader -n \\"$NS\\" -c app -- stat -c \\"%a %g\\" /data/report.txt 2>/dev/null)\\" = \\"640 4004\\" ]"]}, {"label": "앱 컨테이너가 파일을 읽을 수 있다", "cmd": ["sh", "-c", "kubectl exec reader -n \\"$NS\\" -c app -- cat /data/report.txt 2>/dev/null | grep -q quarterly-report-ok"]}]', '[{"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "sysctl 사용하기", "url": "https://kubernetes.io/docs/tasks/administer-cluster/sysctl-cluster/"}, {"title": "Projected 서비스 어카운트 토큰", "url": "https://kubernetes.io/docs/concepts/storage/projected-volumes/#serviceaccounttoken"}, {"title": "EndpointSlice", "url": "https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}, {"title": "사이드카 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 701 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 701, 2, '거부된 sysctl 가려내기', '`/tmp/tuned.yaml` 은 Pod `tuned` 에 커널 설정(sysctl) 세 개를 주는 파일입니다. 그대로 `kubectl apply` 하면 **네임스페이스의 보안 수준(PodSecurity)이 Pod 를 거부**합니다.

1. 거부 메시지를 읽고 **거부된 sysctl 의 이름**을 `/tmp/forbidden.txt` 에 저장하세요.
2. 파일에서 그 설정만 빼고, 나머지 두 설정은 그대로 둔 채로 Pod `tuned` 를 Ready 로 만드세요.

나머지 두 값은 Pod 안에서 실제로 적용되어 있어야 합니다.', 'apply 가 돌려주는 오류 문장 끝에 이유와 이름이 있습니다. 이름이 비슷해 보인다고 안전한 것은 아니니 메시지가 알려 주는 것만 빼세요.', 'kubectl apply -n $NS -f /tmp/tuned.yaml
echo net.core.somaxconn > /tmp/forbidden.txt
sed -i ''/net.core.somaxconn/d'' /tmp/tuned.yaml
cat /tmp/tuned.yaml
kubectl apply -n $NS -f /tmp/tuned.yaml
kubectl wait --for=condition=ready pod/tuned -n $NS --timeout=120s
kubectl exec tuned -n $NS -- cat /proc/sys/net/ipv4/ip_local_port_range /proc/sys/net/ipv4/tcp_fin_timeout

# ''forbidden sysctls (net.core.somaxconn)'' — 쿠버네티스가 안전하다고 허용하는 sysctl 은 몇 개뿐이고(예: ip_local_port_range, tcp_fin_timeout), 나머지는 같은 노드의 다른 Pod 에 영향을 줄 수 있어 baseline 에서 거부된다. sysctl 은 Pod 단위(spec.securityContext.sysctls)로만 줄 수 있다', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete deployment web -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete job report -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete service web -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1; kubectl delete networkpolicy --all -n \\"$NS\\" --wait=false >/dev/null 2>&1; kubectl delete pod --all -n \\"$NS\\" --grace-period=1 --wait=false >/dev/null 2>&1; for i in $(seq 1 40); do [ \\"$(kubectl get pod -n \\"$NS\\" -o name 2>/dev/null | wc -l)\\" = 0 ] && break; sleep 1; done\\ncat > /tmp/tuned.yaml <<''EOF''\\napiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: tuned\\nspec:\\n  securityContext:\\n    sysctls:\\n    - {name: net.ipv4.ip_local_port_range, value: \\"40000 40100\\"}\\n    - {name: net.core.somaxconn, value: \\"1024\\"}\\n    - {name: net.ipv4.tcp_fin_timeout, value: \\"20\\"}\\n  containers:\\n  - name: app\\n    image: busybox\\n    command: [\\"sh\\", \\"-c\\", \\"sleep 3600\\"]\\nEOF\\ntrue"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:]\\" < /tmp/forbidden.txt)\\" = net.core.somaxconn ] ) && ( [ \\"$(kubectl get pod tuned -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ] ) && ( [ \\"$(kubectl exec tuned -n \\"$NS\\" -- cat /proc/sys/net/ipv4/ip_local_port_range 2>/dev/null | awk ''{print $1\\" \\"$2}'')\\" = \\"40000 40100\\" ] ) && ( [ \\"$(kubectl exec tuned -n \\"$NS\\" -- cat /proc/sys/net/ipv4/tcp_fin_timeout 2>/dev/null)\\" = 20 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "거부된 sysctl 의 이름을 저장했다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /tmp/forbidden.txt)\\" = net.core.somaxconn ]"]}, {"label": "Pod 가 Ready 다", "cmd": ["sh", "-c", "[ \\"$(kubectl get pod tuned -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ]"]}, {"label": "로컬 포트 범위가 파일에 적은 값으로 적용됐다", "cmd": ["sh", "-c", "[ \\"$(kubectl exec tuned -n \\"$NS\\" -- cat /proc/sys/net/ipv4/ip_local_port_range 2>/dev/null | awk ''{print $1\\" \\"$2}'')\\" = \\"40000 40100\\" ]"]}, {"label": "연결 정리 시간이 파일에 적은 값으로 적용됐다", "cmd": ["sh", "-c", "[ \\"$(kubectl exec tuned -n \\"$NS\\" -- cat /proc/sys/net/ipv4/tcp_fin_timeout 2>/dev/null)\\" = 20 ]"]}]', '[{"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "sysctl 사용하기", "url": "https://kubernetes.io/docs/tasks/administer-cluster/sysctl-cluster/"}, {"title": "Projected 서비스 어카운트 토큰", "url": "https://kubernetes.io/docs/concepts/storage/projected-volumes/#serviceaccounttoken"}, {"title": "EndpointSlice", "url": "https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}, {"title": "사이드카 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 701 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 701, 3, '대상과 수명이 정해진 전용 토큰', 'Pod `biller` 를 만드세요. 이미지 `busybox`, 컨테이너 이름 `biller`, 명령 `sleep 3600` 입니다.

- Pod 에 **기본 서비스 어카운트 토큰은 넣지 않는다** (`/var/run/secrets/kubernetes.io/serviceaccount/token` 이 없어야 함)
- 대신 **결제 서비스 전용 토큰**을 `/var/run/billing/token` 파일로 넣는다. 이 토큰은 **대상(audience)이 `billing.example.com`**, **유효 시간이 1800초** 로 발급받습니다.

그다음 Pod 안의 토큰을 풀어서 **`sub`(토큰의 주인) 값**만 `/tmp/sub.txt` 에 저장하세요.', '서비스 어카운트 토큰을 볼륨으로 넣는 방식(projected)이 있습니다. 토큰(JWT)은 점(.)으로 나뉜 세 조각이고, 가운데 조각이 내용입니다. `-` 와 `_` 는 base64 의 `+` 와 `/` 로 바꿔서 풀어야 하고, 길이가 맞지 않으면 끝 글자가 잘릴 수 있으니 패딩(`=`)이 필요할 수 있습니다.', 'cat > /tmp/biller.yaml <<''EOF''
apiVersion: v1
kind: Pod
metadata:
  name: biller
spec:
  automountServiceAccountToken: false
  containers:
  - name: biller
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
    volumeMounts:
    - {name: billing, mountPath: /var/run/billing, readOnly: true}
  volumes:
  - name: billing
    projected:
      sources:
      - serviceAccountToken:
          audience: billing.example.com
          expirationSeconds: 1800
          path: token
EOF
kubectl apply -n $NS -f /tmp/biller.yaml
kubectl wait --for=condition=ready pod/biller -n $NS --timeout=120s
kubectl exec biller -n $NS -- cat /var/run/billing/token | cut -d. -f2 | tr ''_-'' ''/+'' | awk ''{n=length($0)%4; s=$0; if(n==2) s=s"=="; else if(n==3) s=s"="; print s}'' | base64 -d 2>/dev/null
echo
kubectl exec biller -n $NS -- cat /var/run/billing/token | cut -d. -f2 | tr ''_-'' ''/+'' | awk ''{n=length($0)%4; s=$0; if(n==2) s=s"=="; else if(n==3) s=s"="; print s}'' | base64 -d 2>/dev/null | grep -o ''"sub":"[^"]*"'' | cut -d''"'' -f4 > /tmp/sub.txt
cat /tmp/sub.txt

# aud(받는 서비스)와 exp-iat(수명 1800초)가 요청한 값 그대로다. 기본 토큰은 어느 서비스에나 내밀 수 있는 만능 열쇠에 가깝지만, 이 토큰은 billing 서비스만 받아 준다. sub 는 system:serviceaccount:네임스페이스:default', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete deployment web -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete job report -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete service web -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1; kubectl delete networkpolicy --all -n \\"$NS\\" --wait=false >/dev/null 2>&1; kubectl delete pod --all -n \\"$NS\\" --grace-period=1 --wait=false >/dev/null 2>&1; for i in $(seq 1 40); do [ \\"$(kubectl get pod -n \\"$NS\\" -o name 2>/dev/null | wc -l)\\" = 0 ] && break; sleep 1; done\\ntrue"]', '["sh", "-c", "( [ \\"$(kubectl get pod biller -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ] ) && ( ! kubectl exec biller -n \\"$NS\\" -- test -e /var/run/secrets/kubernetes.io/serviceaccount/token 2>/dev/null && kubectl exec biller -n \\"$NS\\" -- true 2>/dev/null ) && ( kubectl exec biller -n \\"$NS\\" -- cat /var/run/billing/token 2>/dev/null | cut -d. -f2 | tr ''_-'' ''/+'' | awk ''{n=length($0)%4; s=$0; if(n==2) s=s\\"==\\"; else if(n==3) s=s\\"=\\"; print s}'' | base64 -d 2>/dev/null | grep -q ''\\"aud\\":\\\\[\\"billing.example.com\\"\\\\]'' ) && ( c=\\"$(kubectl exec biller -n \\"$NS\\" -- cat /var/run/billing/token 2>/dev/null | cut -d. -f2 | tr ''_-'' ''/+'' | awk ''{n=length($0)%4; s=$0; if(n==2) s=s\\"==\\"; else if(n==3) s=s\\"=\\"; print s}'' | base64 -d 2>/dev/null)\\"; e=\\"$(echo \\"$c\\" | grep -o ''\\"exp\\":[0-9]*'' | cut -d: -f2)\\"; i=\\"$(echo \\"$c\\" | grep -o ''\\"iat\\":[0-9]*'' | cut -d: -f2)\\"; [ -n \\"$e\\" ] && [ -n \\"$i\\" ] && [ $((e - i)) = 1800 ] ) && ( s=\\"$(kubectl exec biller -n \\"$NS\\" -- cat /var/run/billing/token 2>/dev/null | cut -d. -f2 | tr ''_-'' ''/+'' | awk ''{n=length($0)%4; s=$0; if(n==2) s=s\\"==\\"; else if(n==3) s=s\\"=\\"; print s}'' | base64 -d 2>/dev/null | grep -o ''\\"sub\\":\\"[^\\"]*\\"'' | cut -d''\\"'' -f4)\\"; [ -n \\"$s\\" ] && [ \\"$(tr -d \\"[:space:]\\" < /tmp/sub.txt)\\" = \\"$s\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "Pod 가 Ready 다", "cmd": ["sh", "-c", "[ \\"$(kubectl get pod biller -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Ready\\")].status}'' 2>/dev/null)\\" = True ]"]}, {"label": "기본 서비스 어카운트 토큰은 들어 있지 않다", "cmd": ["sh", "-c", "! kubectl exec biller -n \\"$NS\\" -- test -e /var/run/secrets/kubernetes.io/serviceaccount/token 2>/dev/null && kubectl exec biller -n \\"$NS\\" -- true 2>/dev/null"]}, {"label": "전용 토큰의 대상이 정해진 서비스 하나다", "cmd": ["sh", "-c", "kubectl exec biller -n \\"$NS\\" -- cat /var/run/billing/token 2>/dev/null | cut -d. -f2 | tr ''_-'' ''/+'' | awk ''{n=length($0)%4; s=$0; if(n==2) s=s\\"==\\"; else if(n==3) s=s\\"=\\"; print s}'' | base64 -d 2>/dev/null | grep -q ''\\"aud\\":\\\\[\\"billing.example.com\\"\\\\]''"]}, {"label": "전용 토큰의 유효 시간이 정해진 값이다", "cmd": ["sh", "-c", "c=\\"$(kubectl exec biller -n \\"$NS\\" -- cat /var/run/billing/token 2>/dev/null | cut -d. -f2 | tr ''_-'' ''/+'' | awk ''{n=length($0)%4; s=$0; if(n==2) s=s\\"==\\"; else if(n==3) s=s\\"=\\"; print s}'' | base64 -d 2>/dev/null)\\"; e=\\"$(echo \\"$c\\" | grep -o ''\\"exp\\":[0-9]*'' | cut -d: -f2)\\"; i=\\"$(echo \\"$c\\" | grep -o ''\\"iat\\":[0-9]*'' | cut -d: -f2)\\"; [ -n \\"$e\\" ] && [ -n \\"$i\\" ] && [ $((e - i)) = 1800 ]"]}, {"label": "토큰의 sub 값을 저장했다", "cmd": ["sh", "-c", "s=\\"$(kubectl exec biller -n \\"$NS\\" -- cat /var/run/billing/token 2>/dev/null | cut -d. -f2 | tr ''_-'' ''/+'' | awk ''{n=length($0)%4; s=$0; if(n==2) s=s\\"==\\"; else if(n==3) s=s\\"=\\"; print s}'' | base64 -d 2>/dev/null | grep -o ''\\"sub\\":\\"[^\\"]*\\"'' | cut -d''\\"'' -f4)\\"; [ -n \\"$s\\" ] && [ \\"$(tr -d \\"[:space:]\\" < /tmp/sub.txt)\\" = \\"$s\\" ]"]}]', '[{"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "sysctl 사용하기", "url": "https://kubernetes.io/docs/tasks/administer-cluster/sysctl-cluster/"}, {"title": "Projected 서비스 어카운트 토큰", "url": "https://kubernetes.io/docs/concepts/storage/projected-volumes/#serviceaccounttoken"}, {"title": "EndpointSlice", "url": "https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}, {"title": "사이드카 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 701 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 701, 4, '지우는 중인 Pod 는 엔드포인트에서 어떻게 보일까', '`/tmp/web.yaml` 로 Deployment `web`(Pod 2개)과 Service `web` 이 만들어져 있습니다. 이 앱은 SIGTERM 에 반응하지 않고, 종료 유예 시간은 150초입니다. (`kubectl rollout status deployment/web` 로 둘 다 뜬 것을 확인한 뒤 하세요)

Pod 하나를 **지우고**, 그 Pod 가 아직 `Terminating` 인 동안 서비스의 **EndpointSlice** 에서 그 Pod 의 상태를 읽으세요.

- 지운 Pod 의 이름 → `/tmp/gone.txt`
- 그 Pod 의 `ready`, `serving`, `terminating` 값을 이 순서대로 공백으로 이어 한 줄로 → `/tmp/cond.txt`

Deployment 의 개수나 설정은 건드리지 않습니다.', '삭제 명령은 Pod 가 사라질 때까지 기다리는 것이 기본입니다. 기다리지 않는 옵션을 쓰세요. 서비스의 EndpointSlice 는 서비스 이름 라벨로 찾을 수 있고, 엔드포인트마다 conditions 아래에 세 값이 있습니다.', 'kubectl rollout status deployment/web -n $NS --timeout=120s
pod=$(kubectl get pod -n $NS -l app=web -o jsonpath=''{.items[0].metadata.name}'')
kubectl delete pod $pod -n $NS --wait=false
echo $pod > /tmp/gone.txt
sleep 2
kubectl get pods -n $NS -l app=web
kubectl get endpointslice -n $NS -l kubernetes.io/service-name=web -o jsonpath=''{range .items[*].endpoints[*]}{.targetRef.name} {.conditions.ready} {.conditions.serving} {.conditions.terminating}{"\\n"}{end}'' | awk -v p=$pod ''$1==p{print $2, $3, $4}'' > /tmp/cond.txt
cat /tmp/cond.txt

# false true true: ready 는 false 라 새 요청은 가지 않지만, serving 이 true 라 이미 들어온 요청을 끝까지 처리할 수 있고 terminating 이 true 다. 쿠버네티스는 지우는 Pod 를 목록에서 바로 없애지 않고 ''새 요청만 받지 않는'' 상태로 남겨 둔다', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete deployment web -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete job report -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete service web -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1; kubectl delete networkpolicy --all -n \\"$NS\\" --wait=false >/dev/null 2>&1; kubectl delete pod --all -n \\"$NS\\" --grace-period=1 --wait=false >/dev/null 2>&1; for i in $(seq 1 40); do [ \\"$(kubectl get pod -n \\"$NS\\" -o name 2>/dev/null | wc -l)\\" = 0 ] && break; sleep 1; done\\ncat > /tmp/web.yaml <<''EOF''\\napiVersion: apps/v1\\nkind: Deployment\\nmetadata:\\n  name: web\\nspec:\\n  replicas: 2\\n  selector:\\n    matchLabels: {app: web}\\n  template:\\n    metadata:\\n      labels: {app: web}\\n    spec:\\n      terminationGracePeriodSeconds: 150\\n      containers:\\n      - name: web\\n        image: busybox\\n        command: [\\"sleep\\", \\"3600\\"]\\n---\\napiVersion: v1\\nkind: Service\\nmetadata:\\n  name: web\\nspec:\\n  selector: {app: web}\\n  ports:\\n  - port: 80\\n    targetPort: 80\\nEOF\\nkubectl apply -n \\"$NS\\" -f /tmp/web.yaml >/dev/null 2>&1\\ntrue"]', '["sh", "-c", "( d=\\"$(tr -d \\"[:space:]\\" < /tmp/gone.txt)\\"; [ -n \\"$d\\" ] && [ \\"$(kubectl get pod \\"$d\\" -n \\"$NS\\" -o jsonpath=''{.metadata.labels.app}'' 2>/dev/null)\\" = web ] && [ -n \\"$(kubectl get pod \\"$d\\" -n \\"$NS\\" -o jsonpath=''{.metadata.deletionTimestamp}'' 2>/dev/null)\\" ] ) && ( d=\\"$(tr -d \\"[:space:]\\" < /tmp/gone.txt)\\"; ok=1; for i in 1 2 3 4 5; do live=\\"$(kubectl get endpointslice -n \\"$NS\\" -l kubernetes.io/service-name=web -o jsonpath=''{range .items[*].endpoints[*]}{.targetRef.name} {.conditions.ready} {.conditions.serving} {.conditions.terminating}{\\"\\\\n\\"}{end}'' 2>/dev/null | awk -v p=\\"$d\\" ''$1==p{print $2, $3, $4}'')\\"; if [ -n \\"$d\\" ] && [ -n \\"$live\\" ] && [ \\"$(tr -s \\"[:space:]\\" \\" \\" < /tmp/cond.txt | sed \\"s/^ //; s/ $//\\")\\" = \\"$live\\" ]; then ok=0; break; fi; sleep 1; done; [ $ok = 0 ] ) && ( [ \\"$(kubectl get deployment web -n \\"$NS\\" -o jsonpath=''{.spec.replicas}'' 2>/dev/null)\\" = 2 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "지운 Pod 가 아직 Terminating 이다", "cmd": ["sh", "-c", "d=\\"$(tr -d \\"[:space:]\\" < /tmp/gone.txt)\\"; [ -n \\"$d\\" ] && [ \\"$(kubectl get pod \\"$d\\" -n \\"$NS\\" -o jsonpath=''{.metadata.labels.app}'' 2>/dev/null)\\" = web ] && [ -n \\"$(kubectl get pod \\"$d\\" -n \\"$NS\\" -o jsonpath=''{.metadata.deletionTimestamp}'' 2>/dev/null)\\" ]"]}, {"label": "그 Pod 의 엔드포인트 상태 세 값을 읽어 저장했다", "cmd": ["sh", "-c", "d=\\"$(tr -d \\"[:space:]\\" < /tmp/gone.txt)\\"; ok=1; for i in 1 2 3 4 5; do live=\\"$(kubectl get endpointslice -n \\"$NS\\" -l kubernetes.io/service-name=web -o jsonpath=''{range .items[*].endpoints[*]}{.targetRef.name} {.conditions.ready} {.conditions.serving} {.conditions.terminating}{\\"\\\\n\\"}{end}'' 2>/dev/null | awk -v p=\\"$d\\" ''$1==p{print $2, $3, $4}'')\\"; if [ -n \\"$d\\" ] && [ -n \\"$live\\" ] && [ \\"$(tr -s \\"[:space:]\\" \\" \\" < /tmp/cond.txt | sed \\"s/^ //; s/ $//\\")\\" = \\"$live\\" ]; then ok=0; break; fi; sleep 1; done; [ $ok = 0 ]"]}, {"label": "Deployment 는 그대로 2개다", "cmd": ["sh", "-c", "[ \\"$(kubectl get deployment web -n \\"$NS\\" -o jsonpath=''{.spec.replicas}'' 2>/dev/null)\\" = 2 ]"]}]', '[{"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "sysctl 사용하기", "url": "https://kubernetes.io/docs/tasks/administer-cluster/sysctl-cluster/"}, {"title": "Projected 서비스 어카운트 토큰", "url": "https://kubernetes.io/docs/concepts/storage/projected-volumes/#serviceaccounttoken"}, {"title": "EndpointSlice", "url": "https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}, {"title": "사이드카 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 701 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 701, 5, 'Pod 에 걸리는 정책 가려내기', '`/tmp/policies.yaml` 로 Pod `target` 과 NetworkPolicy 8개가 만들어져 있습니다. 정책 이름만 봐서는 무엇이 걸리는지 알 수 없습니다.

- Pod `target` 에 **적용되는 정책**(Pod 선택 조건에 이 Pod 가 걸리는 것, 들어오는 쪽이든 나가는 쪽이든)의 이름을 한 줄에 하나씩 → `/tmp/applied.txt`
- 그 정책들이 **들어오는 접속(Ingress)을 허용하며 연 포트 번호**를 중복 없이, 작은 수부터 한 줄에 하나씩 → `/tmp/ports.txt`

정책 자체는 고치지 마세요.', 'Pod 의 라벨을 먼저 확인하세요. 정책의 Pod 선택은 라벨 일치(matchLabels)뿐 아니라 `In`, `NotIn`, `Exists` 같은 식(matchExpressions)으로도 쓸 수 있고, 빈 선택은 모든 Pod 입니다.', 'kubectl get pod target -n $NS --show-labels
kubectl describe networkpolicy -n $NS | grep -E ''^Name:|PodSelector|Allowing|To Port|Policy Types''
echo ''--''
printf ''alder\\nbirch\\ncedar\\ndogwood\\nginkgo\\n'' > /tmp/applied.txt
printf ''5432\\n6379\\n9187\\n'' > /tmp/ports.txt

# target 은 app=db tier=data env=prod. alder(app=db)·birch(tier=data)·cedar(모든 Pod)·dogwood(app 이 cache 또는 db)·ginkgo(app=db, 나가는 방향) 가 걸린다. elm 은 env=dev 라, fir 은 env 가 prod·stage 가 아니어야 해서, hazel 은 team 라벨이 있어야 해서 걸리지 않는다. cedar 는 허용 규칙이 없어 포트를 더하지 않는다. 열린 포트 = 5432, 9187, 6379 의 합집합', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete deployment web -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete job report -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete service web -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1; kubectl delete networkpolicy --all -n \\"$NS\\" --wait=false >/dev/null 2>&1; kubectl delete pod --all -n \\"$NS\\" --grace-period=1 --wait=false >/dev/null 2>&1; for i in $(seq 1 40); do [ \\"$(kubectl get pod -n \\"$NS\\" -o name 2>/dev/null | wc -l)\\" = 0 ] && break; sleep 1; done\\ncat > /tmp/policies.yaml <<''EOF''\\napiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: target\\n  labels: {app: db, tier: data, env: prod}\\nspec:\\n  containers:\\n  - name: app\\n    image: busybox\\n    command: [\\"sh\\", \\"-c\\", \\"sleep 3600\\"]\\n---\\napiVersion: networking.k8s.io/v1\\nkind: NetworkPolicy\\nmetadata: {name: alder}\\nspec:\\n  podSelector:\\n    matchLabels: {app: db}\\n  policyTypes: [Ingress]\\n  ingress:\\n  - from:\\n    - podSelector:\\n        matchLabels: {app: web}\\n    ports:\\n    - {protocol: TCP, port: 5432}\\n---\\napiVersion: networking.k8s.io/v1\\nkind: NetworkPolicy\\nmetadata: {name: birch}\\nspec:\\n  podSelector:\\n    matchLabels: {tier: data}\\n  policyTypes: [Ingress]\\n  ingress:\\n  - from:\\n    - podSelector:\\n        matchLabels: {app: monitor}\\n    ports:\\n    - {protocol: TCP, port: 9187}\\n---\\napiVersion: networking.k8s.io/v1\\nkind: NetworkPolicy\\nmetadata: {name: cedar}\\nspec:\\n  podSelector: {}\\n  policyTypes: [Ingress]\\n---\\napiVersion: networking.k8s.io/v1\\nkind: NetworkPolicy\\nmetadata: {name: dogwood}\\nspec:\\n  podSelector:\\n    matchExpressions:\\n    - {key: app, operator: In, values: [cache, db]}\\n  policyTypes: [Ingress]\\n  ingress:\\n  - from:\\n    - podSelector:\\n        matchLabels: {app: web}\\n    ports:\\n    - {protocol: TCP, port: 6379}\\n---\\napiVersion: networking.k8s.io/v1\\nkind: NetworkPolicy\\nmetadata: {name: elm}\\nspec:\\n  podSelector:\\n    matchLabels: {app: db, env: dev}\\n  policyTypes: [Ingress]\\n  ingress:\\n  - from:\\n    - podSelector:\\n        matchLabels: {app: web}\\n    ports:\\n    - {protocol: TCP, port: 8080}\\n---\\napiVersion: networking.k8s.io/v1\\nkind: NetworkPolicy\\nmetadata: {name: fir}\\nspec:\\n  podSelector:\\n    matchExpressions:\\n    - {key: env, operator: NotIn, values: [prod, stage]}\\n  policyTypes: [Ingress]\\n  ingress:\\n  - from:\\n    - podSelector:\\n        matchLabels: {app: web}\\n    ports:\\n    - {protocol: TCP, port: 7000}\\n---\\napiVersion: networking.k8s.io/v1\\nkind: NetworkPolicy\\nmetadata: {name: ginkgo}\\nspec:\\n  podSelector:\\n    matchLabels: {app: db}\\n  policyTypes: [Egress]\\n  egress:\\n  - to:\\n    - namespaceSelector:\\n        matchLabels:\\n          kubernetes.io/metadata.name: kube-system\\n    ports:\\n    - {protocol: UDP, port: 53}\\n---\\napiVersion: networking.k8s.io/v1\\nkind: NetworkPolicy\\nmetadata: {name: hazel}\\nspec:\\n  podSelector:\\n    matchExpressions:\\n    - {key: team, operator: Exists}\\n  policyTypes: [Ingress]\\n  ingress:\\n  - from:\\n    - podSelector:\\n        matchLabels: {app: web}\\n    ports:\\n    - {protocol: TCP, port: 4000}\\nEOF\\nkubectl apply -n \\"$NS\\" -f /tmp/policies.yaml >/dev/null 2>&1\\ntrue"]', '["sh", "-c", "( [ \\"$(kubectl get networkpolicy -n \\"$NS\\" --no-headers 2>/dev/null | wc -l | tr -d \\" \\")\\" = 8 ] ) && ( [ -s /tmp/applied.txt ] && [ \\"$(sed \\"s/[[:space:]]//g\\" /tmp/applied.txt | grep -v \\"^$\\" | sort | tr \\"\\\\n\\" \\" \\")\\" = \\"alder birch cedar dogwood ginkgo \\" ] ) && ( [ -s /tmp/ports.txt ] && [ \\"$(sed \\"s/[[:space:]]//g\\" /tmp/ports.txt | grep -v \\"^$\\" | tr \\"\\\\n\\" \\" \\")\\" = \\"5432 6379 9187 \\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "정책 8개를 그대로 두었다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy -n \\"$NS\\" --no-headers 2>/dev/null | wc -l | tr -d \\" \\")\\" = 8 ]"]}, {"label": "걸리는 정책 이름을 저장했다", "cmd": ["sh", "-c", "[ -s /tmp/applied.txt ] && [ \\"$(sed \\"s/[[:space:]]//g\\" /tmp/applied.txt | grep -v \\"^$\\" | sort | tr \\"\\\\n\\" \\" \\")\\" = \\"alder birch cedar dogwood ginkgo \\" ]"]}, {"label": "열린 포트를 작은 수부터 저장했다", "cmd": ["sh", "-c", "[ -s /tmp/ports.txt ] && [ \\"$(sed \\"s/[[:space:]]//g\\" /tmp/ports.txt | grep -v \\"^$\\" | tr \\"\\\\n\\" \\" \\")\\" = \\"5432 6379 9187 \\" ]"]}]', '[{"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "sysctl 사용하기", "url": "https://kubernetes.io/docs/tasks/administer-cluster/sysctl-cluster/"}, {"title": "Projected 서비스 어카운트 토큰", "url": "https://kubernetes.io/docs/concepts/storage/projected-volumes/#serviceaccounttoken"}, {"title": "EndpointSlice", "url": "https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}, {"title": "사이드카 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 701 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 701, 6, '숫자 대신 포트 이름으로 허용하기', 'Pod `api`(라벨 `app=api`)는 포트 두 개에 이름을 붙여 열어 둡니다. NetworkPolicy `stats-in` 을 만드세요.

- 적용 대상: 라벨 `app=api` 인 Pod, 종류는 **Ingress 만**
- 허용: 같은 네임스페이스의 라벨 `app=monitor` 인 Pod 에서 오는 **통계용 포트(9090 번)** 로의 TCP 접속 하나뿐

포트는 번호(9090)가 아니라 **Pod 에 붙은 그 포트의 이름**으로 쓰세요. 포트 번호가 바뀌어도 정책을 고치지 않아도 되게 하려는 것입니다.', '`kubectl get pod api -o yaml` 에서 ports 에 붙은 이름을 찾으세요. NetworkPolicy 의 port 칸에는 숫자 대신 그 이름을 문자열로 쓸 수 있습니다.', 'kubectl get pod api -n $NS -o jsonpath=''{.spec.containers[0].ports}''
cat > /tmp/stats.yaml <<''EOF''
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: stats-in
spec:
  podSelector:
    matchLabels:
      app: api
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: monitor
    ports:
    - protocol: TCP
      port: stats
EOF
kubectl apply -n $NS -f /tmp/stats.yaml
kubectl describe networkpolicy -n $NS stats-in

# 포트 이름은 Pod 의 containerPort 이름과 맞춰 풀린다. 앱이 8080→8081 처럼 번호를 바꿔도 이름이 같으면 정책은 그대로 쓸 수 있다', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete deployment web -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete job report -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete service web -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1; kubectl delete networkpolicy --all -n \\"$NS\\" --wait=false >/dev/null 2>&1; kubectl delete pod --all -n \\"$NS\\" --grace-period=1 --wait=false >/dev/null 2>&1; for i in $(seq 1 40); do [ \\"$(kubectl get pod -n \\"$NS\\" -o name 2>/dev/null | wc -l)\\" = 0 ] && break; sleep 1; done\\nkubectl apply -n \\"$NS\\" -f - >/dev/null 2>&1 <<''EOF''\\napiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: api\\n  labels: {app: api}\\nspec:\\n  containers:\\n  - name: api\\n    image: busybox\\n    command: [\\"sh\\", \\"-c\\", \\"sleep 3600\\"]\\n    ports:\\n    - {name: serve, containerPort: 8080}\\n    - {name: stats, containerPort: 9090}\\nEOF\\ntrue"]', '["sh", "-c", "( [ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.podSelector.matchLabels.app}'' 2>/dev/null)\\" = api ] && [ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.policyTypes[*]}'' 2>/dev/null)\\" = Ingress ] ) && ( [ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{range .spec.ingress[*].from[*]}x{end}'' 2>/dev/null)\\" = x ] && [ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].podSelector.matchLabels.app}'' 2>/dev/null)\\" = monitor ] && [ -z \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].namespaceSelector}'' 2>/dev/null)\\" ] && [ -z \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].ipBlock}'' 2>/dev/null)\\" ] ) && ( [ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{range .spec.ingress[*].ports[*]}x{end}'' 2>/dev/null)\\" = x ] && [ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].ports[0].port}'' 2>/dev/null)\\" = stats ] ) && ( p=\\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].ports[0].protocol}'' 2>/dev/null)\\"; [ -z \\"$p\\" ] || [ \\"$p\\" = TCP ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "api Pod 의 들어오는 방향만 다룬다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.podSelector.matchLabels.app}'' 2>/dev/null)\\" = api ] && [ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.policyTypes[*]}'' 2>/dev/null)\\" = Ingress ]"]}, {"label": "허용 대상이 같은 네임스페이스의 app=monitor Pod 하나다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{range .spec.ingress[*].from[*]}x{end}'' 2>/dev/null)\\" = x ] && [ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].podSelector.matchLabels.app}'' 2>/dev/null)\\" = monitor ] && [ -z \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].namespaceSelector}'' 2>/dev/null)\\" ] && [ -z \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].from[0].ipBlock}'' 2>/dev/null)\\" ]"]}, {"label": "포트 항목이 하나뿐이고 포트 번호가 아닌 이름으로 적었다", "cmd": ["sh", "-c", "[ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{range .spec.ingress[*].ports[*]}x{end}'' 2>/dev/null)\\" = x ] && [ \\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].ports[0].port}'' 2>/dev/null)\\" = stats ]"]}, {"label": "TCP 다", "cmd": ["sh", "-c", "p=\\"$(kubectl get networkpolicy stats-in -n \\"$NS\\" -o jsonpath=''{.spec.ingress[0].ports[0].protocol}'' 2>/dev/null)\\"; [ -z \\"$p\\" ] || [ \\"$p\\" = TCP ]"]}]', '[{"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "sysctl 사용하기", "url": "https://kubernetes.io/docs/tasks/administer-cluster/sysctl-cluster/"}, {"title": "Projected 서비스 어카운트 토큰", "url": "https://kubernetes.io/docs/concepts/storage/projected-volumes/#serviceaccounttoken"}, {"title": "EndpointSlice", "url": "https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}, {"title": "사이드카 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 701 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 701, 7, '끝나지 않는 Job 고치기', '`/tmp/report.yaml` 로 Job `report` 가 만들어져 있습니다. 일하는 컨테이너(`job`)는 몇 초 뒤 끝나는데, 로그를 내보내는 컨테이너(`logship`)가 계속 돌아서 **Job 이 끝나지 않습니다.** (Pod 를 확인해 보세요)

로그를 내보내는 컨테이너는 **일하는 동안 계속 살아 있어야 하고**, 일이 끝나면 Job 이 `Complete` 가 되어야 합니다. 두 컨테이너와 그 명령은 그대로 두고, 파일을 고쳐 Job `report` 를 다시 만든 뒤 `Complete` 가 될 때까지 기다리세요. (Job 의 Pod 템플릿은 만든 뒤에는 바꿀 수 없습니다)', '`kubectl get pod` 의 READY 열과 STATUS 를 보세요. 일반 컨테이너가 아닌, 앱보다 먼저 떠서 앱이 끝나면 함께 정리되는 방식의 보조 컨테이너가 있습니다.', 'kubectl get pods -n $NS
kubectl delete job report -n $NS --wait=false
cat > /tmp/report.yaml <<''EOF''
apiVersion: batch/v1
kind: Job
metadata:
  name: report
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      initContainers:
      - name: logship
        image: busybox
        restartPolicy: Always
        command: ["sh", "-c", "while true; do date; sleep 5; done"]
      containers:
      - name: job
        image: busybox
        command: ["sh", "-c", "echo working; sleep 5; echo done"]
EOF
for i in 1 2 3 4 5 6 7 8 9 10; do kubectl get job report -n $NS >/dev/null 2>&1 || break; sleep 1; done
kubectl apply -n $NS -f /tmp/report.yaml
kubectl wait --for=condition=complete job/report -n $NS --timeout=120s
kubectl get pods -n $NS

# 사이드카를 initContainers 에 두고 restartPolicy: Always 를 주면 앱(job)보다 먼저 떠서 계속 돌다가, 앱 컨테이너가 모두 끝나면 쿠버네티스가 종료시킨다. 일반 컨테이너로 두면 둘 다 끝나야 Pod 가 끝난다', '["sh", "-c", "rm -rf /tmp/*.txt /tmp/*.yaml; kubectl delete deployment web -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete job report -n \\"$NS\\" --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete service web -n \\"$NS\\" --ignore-not-found >/dev/null 2>&1; kubectl delete networkpolicy --all -n \\"$NS\\" --wait=false >/dev/null 2>&1; kubectl delete pod --all -n \\"$NS\\" --grace-period=1 --wait=false >/dev/null 2>&1; for i in $(seq 1 40); do [ \\"$(kubectl get pod -n \\"$NS\\" -o name 2>/dev/null | wc -l)\\" = 0 ] && break; sleep 1; done\\ncat > /tmp/report.yaml <<''EOF''\\napiVersion: batch/v1\\nkind: Job\\nmetadata:\\n  name: report\\nspec:\\n  backoffLimit: 0\\n  template:\\n    spec:\\n      restartPolicy: Never\\n      containers:\\n      - name: job\\n        image: busybox\\n        command: [\\"sh\\", \\"-c\\", \\"echo working; sleep 5; echo done\\"]\\n      - name: logship\\n        image: busybox\\n        command: [\\"sh\\", \\"-c\\", \\"while true; do date; sleep 5; done\\"]\\nEOF\\nkubectl apply -n \\"$NS\\" -f /tmp/report.yaml >/dev/null 2>&1\\ntrue"]', '["sh", "-c", "( [ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Complete\\")].status}'' 2>/dev/null)\\" = True ] ) && ( [ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.initContainers[?(@.name==\\"logship\\")].restartPolicy}'' 2>/dev/null)\\" = Always ] && [ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.containers[*].name}'' 2>/dev/null)\\" = job ] ) && ( [ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.containers[?(@.name==\\"job\\")].command[2]}'' 2>/dev/null)\\" = \\"echo working; sleep 5; echo done\\" ] && [ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.initContainers[?(@.name==\\"logship\\")].command[2]}'' 2>/dev/null)\\" = \\"while true; do date; sleep 5; done\\" ] ) && ( kubectl logs job/report -n \\"$NS\\" -c job 2>/dev/null | grep -q done && [ -n \\"$(kubectl logs job/report -n \\"$NS\\" -c logship 2>/dev/null | head -1)\\" ] ) && ( [ -z \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.spec.activeDeadlineSeconds}'' 2>/dev/null)\\" ] && [ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.status.succeeded}'' 2>/dev/null)\\" = 1 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "Job 이 Complete 다", "cmd": ["sh", "-c", "[ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.status.conditions[?(@.type==\\"Complete\\")].status}'' 2>/dev/null)\\" = True ]"]}, {"label": "로그 컨테이너는 앱보다 먼저 뜨는 보조 컨테이너로 남았다", "cmd": ["sh", "-c", "[ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.initContainers[?(@.name==\\"logship\\")].restartPolicy}'' 2>/dev/null)\\" = Always ] && [ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.containers[*].name}'' 2>/dev/null)\\" = job ]"]}, {"label": "두 컨테이너의 명령은 그대로다", "cmd": ["sh", "-c", "[ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.containers[?(@.name==\\"job\\")].command[2]}'' 2>/dev/null)\\" = \\"echo working; sleep 5; echo done\\" ] && [ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.initContainers[?(@.name==\\"logship\\")].command[2]}'' 2>/dev/null)\\" = \\"while true; do date; sleep 5; done\\" ]"]}, {"label": "일하는 컨테이너가 끝까지 일했고 로그 컨테이너도 일했다", "cmd": ["sh", "-c", "kubectl logs job/report -n \\"$NS\\" -c job 2>/dev/null | grep -q done && [ -n \\"$(kubectl logs job/report -n \\"$NS\\" -c logship 2>/dev/null | head -1)\\" ]"]}, {"label": "시간 제한 같은 우회를 쓰지 않았다", "cmd": ["sh", "-c", "[ -z \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.spec.activeDeadlineSeconds}'' 2>/dev/null)\\" ] && [ \\"$(kubectl get job report -n \\"$NS\\" -o jsonpath=''{.status.succeeded}'' 2>/dev/null)\\" = 1 ]"]}]', '[{"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "sysctl 사용하기", "url": "https://kubernetes.io/docs/tasks/administer-cluster/sysctl-cluster/"}, {"title": "Projected 서비스 어카운트 토큰", "url": "https://kubernetes.io/docs/concepts/storage/projected-volumes/#serviceaccounttoken"}, {"title": "EndpointSlice", "url": "https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}, {"title": "사이드카 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 701 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 701, 8, '토큰의 audience', '서비스 어카운트 토큰을 발급받을 때 audience 를 `billing.example.com` 으로 정했습니다. audience 의 역할로 알맞은 것은?', '토큰을 받아서 확인하는 쪽이 토큰의 어느 값과 자기 자신을 견주는지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["토큰을 쓸 수 있는 네임스페이스를 정한다. 다른 네임스페이스에서는 못 쓴다", "토큰을 받는 서비스를 정한다. 다른 audience 를 기다리는 서비스는 이 토큰을 거절한다", "토큰을 발급할 서비스 어카운트를 정한다. 이름이 audience 와 같아진다", "토큰을 쓸 수 있는 노드를 정한다. 다른 노드의 Pod 는 쓰지 못한다"]', 1, 'audience(`aud`)는 이 토큰을 받아 줄 대상을 적어 둔 값입니다. 토큰을 확인하는 서비스는 `aud` 에 자기 이름이 있을 때만 받아들이므로, 전용 audience 로 발급한 토큰이 새어 나가도 다른 서비스에는 쓸 수 없습니다. 네임스페이스와 서비스 어카운트는 `sub` 와 토큰 안의 kubernetes.io 항목에 함께 담기고, 그 항목에는 Pod 와 노드 정보도 들어 있어 audience 와는 역할이 다릅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 701 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 701, 9, 'Pod 에 커널 설정 주기', '컨테이너가 아니라 Pod 전체의 네트워크 커널 설정을 정하는 필드를 채우세요. 값은 `name` 과 `value` 짝의 목록입니다.', '컨테이너가 아니라 Pod 의 securityContext 아래에 쓰고, 이름은 복수형입니다.', NULL, NULL, '[]', 'fill', '["sysctls", "kernelParams", "tuning", "systemctl"]', NULL, 'Pod 의 `securityContext.sysctls` 에 `name`·`value` 목록으로 씁니다. sysctl 은 Pod 의 네임스페이스에 적용되므로 컨테이너 단위 필드는 없습니다. 쿠버네티스가 안전하다고 보는 것(`net.ipv4.tcp_fin_timeout` 등)만 기본으로 허용되고, 나머지는 거부됩니다. `kernelParams`, `tuning` 은 없는 필드이고 `systemctl` 은 서비스를 다루는 리눅스 명령입니다.', '[0]', 'spec:
  securityContext:
    {0}:
    - name: net.ipv4.tcp_fin_timeout
      value: "20"', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 701 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 701, 10, '거부된 sysctl 을 고치는 순서', 'Pod 파일을 apply 했더니 PodSecurity 가 거부했습니다. 원인을 찾아 고치고, 설정이 정말 적용됐는지 확인하기까지의 순서로 놓으세요.', '무엇이 거부됐는지 알아야 고칠 수 있고, 고쳐야 다시 만들 수 있고, 만들어져야 안을 볼 수 있습니다.', NULL, NULL, '[]', 'order', '["Pod 안에서 /proc/sys 의 값을 읽어 적용을 확인한다", "파일에서 그 sysctl 항목을 뺀다", "오류 메시지에서 거부된 sysctl 이름을 찾는다", "고친 파일로 kubectl apply 를 다시 한다", "Pod 가 Ready 가 될 때까지 기다린다", "kubectl apply 로 파일을 적용해 거부 메시지를 받는다"]', NULL, '거부 메시지에 이유와 이름이 있으니 먼저 적용해 메시지를 받고, 거기서 거부된 sysctl 을 찾아 파일에서 뺍니다. 다시 apply 한 뒤 Pod 가 뜨기를 기다려 `kubectl exec` 로 `/proc/sys` 의 값을 읽으면 실제로 적용됐는지 알 수 있습니다.', '[5, 2, 1, 3, 4, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 701 AND order_index = 10);
