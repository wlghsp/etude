import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 683: k8s 롤아웃·Pod 스펙 읽고 다루기 — 퍼센트로 준 maxSurge·maxUnavailable 이 막힌 롤아웃에서 만드는 ReplicaSet 개수,
# Recreate 배포가 막혔을 때의 Ready 수,
# hostname·subdomain 에 맞는 headless Service 가 없어 DNS 가 안 풀릴 때, dnsPolicy: None + dnsConfig, 서비스 어카운트의 토큰 마운트 끄기를 Pod 에서 되살리기,
# 없는 priorityClassName 으로 거부되는 Pod.
# 단원 63(롤아웃·Pod 스펙·Kustomize·ConfigMap)의 롤아웃·Pod 스펙 주제를 손으로 해 보는 세트. Kustomize 는 482·494·647·667 이 이미 다뤄서 일부러 피했다.
# 겹침 확인: category=k8s 의 terminal 퀘스트 제목 전체와 sibling 세트 파일(set645~set677)의 과제 제목을 대조했다.
#   1 퍼센트 maxSurge/maxUnavailable: 26 은 속도 값을 정수로 주는 설정, 345 는 maxSurge 1·maxUnavailable 0 인 막힌 롤아웃의 available 하나 읽기.
#     퍼센트가 올림(surge)·내림(unavailable)으로 계산돼 새·옛 ReplicaSet 개수가 어떻게 나오는지 세어 보는 건 없음.
#   2 Recreate: 496 은 전략을 Recreate 로 바꾸기. 345 는 롤링 쪽 막힘. Recreate 로 이미지가 틀리면 Ready 가 0 이 되는 대비는 없음.
#   3 hostname·subdomain: 497 은 Pod 에 호스트 이름 달기(hostname 명령 확인), 348·25 는 headless Service 만들기. subdomain 과 Service 이름이 다를 때
#     NXDOMAIN 이 나는 원인을 찾고 고쳐 FQDN 으로 Pod IP 를 얻는 건 없음.
#   4 dnsConfig: 494 는 ndots 하나, 37 은 resolv.conf 읽기. dnsPolicy: None 으로 nameserver·search 를 직접 정하는 건 없음.
#   5 automountServiceAccountToken: 481 은 Pod 에서 false 로 끄기, 487·492 는 serviceAccountName. 서비스 어카운트가 false 일 때 Pod 쪽 true 가 이기는 건 없음.
#   6 priorityClassName: 없음(읽기만 가능한 클러스터 범위 자원이라 만들 수는 없고, 거부 메시지를 읽고 고치는 과제).
#   피한 것: undo --to-revision·change-cause(230·345·496), maxSurge 정수 값(26·345), Kustomize 전부(482·494·647·667), terminationMessagePath(493·654), enableServiceLinks(497), rollout pause/resume·minReadySeconds(26·496).

K = 'kubectl -n "$NS"'
# 같은 세션 네임스페이스에서 과제를 이어 풀기 때문에 앞 과제의 워크로드를 치워 쿼터(pods=12)를 비운다.
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/.s683_*; "
         + K + " delete deployment pct batch rel --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete pod store client dnscheck reader plain urgent --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete service data db-hs --ignore-not-found >/dev/null 2>&1; "
         + K + " delete serviceaccount robot --ignore-not-found >/dev/null 2>&1\n")
# 새 ReplicaSet(리비전 번호가 가장 큰 것)의 원하는 수·Ready 수와, 옛 ReplicaSet 들의 Ready 합계: "새원하는수 새Ready 옛Ready합 옛원하는수합 최대리비전"
RSNUM = lambda app: (K + " get rs -l app=" + app + " -o jsonpath='{range .items[*]}{.metadata.annotations.deployment\\.kubernetes\\.io/revision} {.spec.replicas} {.status.readyReplicas}{\"\\n\"}{end}'"
                     " | awk 'NF{r[NR]=$1+0; s[NR]=$2+0; d[NR]=$3+0; if($1+0>m)m=$1+0} END{for(i=1;i<=NR;i++){if(r[i]==m){a=s[i];b=d[i]}else{c+=d[i]; e+=s[i]}} print a+0, b+0, c+0, e+0, m+0}'")
POD = lambda p, path: K + " get pod " + p + " -o jsonpath='" + path + "'"

b = SetBuilder(683, 'k8s 롤아웃·Pod 스펙 2: 퍼센트 롤링 업데이트, Recreate, hostname DNS, dnsPolicy, 토큰 마운트, priorityClassName',
               '퍼센트로 준 maxSurge·maxUnavailable 이 막힌 롤아웃에서 만드는 Pod 개수 세기, Recreate 배포가 틀린 이미지에서 어떻게 달라지는지, subdomain 과 맞는 headless Service 가 없어 이름이 안 풀릴 때, dnsPolicy None 으로 DNS 설정 직접 정하기, 서비스 어카운트가 끈 토큰을 Pod 에서 켜기, 없는 priorityClassName 으로 거부되는 Pod 를 직접 해 봅니다.',
               'k8s', 'k8s', 63, 273, '🔁',
               [{"title": "Deployment 롤링 업데이트", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-update-deployment"}, {"title": "Pod 의 DNS", "url": "https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/"}, {"title": "서비스 어카운트 구성", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/"}, {"title": "Pod 우선순위", "url": "https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/"}], 683)

# 1
b.nt('퍼센트로 준 롤링 업데이트가 막혔을 때 세어 보기',
     'Deployment `pct`(복제본 **3**, 전략 `maxSurge: 50%`, `maxUnavailable: 50%`)가 있습니다. 먼저 `kubectl rollout status` 로 처음 배포가 끝날 때까지 기다리세요.\n\n그다음 이미지를 일부러 없는 태그 `busybox:no-such-tag` 로 바꿔 롤아웃을 **막히게** 하고, 10초쯤 기다려 진행이 멈춘 뒤 아래 두 숫자를 저장하세요. (고치지는 마세요.)\n\n- `/tmp/new.txt`: 새 버전 ReplicaSet 이 **만들려고 하는 Pod 수**(그 ReplicaSet 의 원하는 복제본 수)\n- `/tmp/old.txt`: 옛 버전 ReplicaSet 에서 **아직 Ready 인 Pod 수**\n\n퍼센트는 올림·내림이 어떻게 적용되는지 먼저 예상해 보고 확인해 보세요.',
     '이미지를 바꾸면 ReplicaSet 이 하나 더 생깁니다. ReplicaSet 의 원하는 수(DESIRED)와 Ready 수 열을 보세요. 어느 쪽이 새것인지는 만든 시각으로 가립니다.',
     "kubectl rollout status deploy/pct -n $NS --timeout=120s\nkubectl set image deploy/pct c=busybox:no-such-tag -n $NS\nsleep 12\nkubectl get rs -n $NS -l app=pct --sort-by=.metadata.creationTimestamp\necho 3 > /tmp/new.txt\necho 2 > /tmp/old.txt\n\n# 3 의 50% = 1.5. maxSurge 는 올려서 2, maxUnavailable 은 내려서 1 이라 최대 Pod 수는 5, 최소 Ready 수는 2.\n# 새 ReplicaSet 은 3 까지 만들려 하고(옛 것이 줄어든 만큼), 옛 ReplicaSet 은 Ready 2 개를 지킨 채 멈춘다",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: pct\n  labels:\n    app: pct\nspec:\n  replicas: 3\n  selector:\n    matchLabels:\n      app: pct\n  strategy:\n    type: RollingUpdate\n    rollingUpdate:\n      maxSurge: 50%\n      maxUnavailable: 50%\n  template:\n    metadata:\n      labels:\n        app: pct\n    spec:\n      terminationGracePeriodSeconds: 0\n      containers:\n      - name: c\n        image: busybox\n        command: [\"sleep\", \"3600\"]\nEOF\n",
     [chk('이미지를 바꿔 롤아웃이 막혀 있다', 'set -- $(' + RSNUM('pct') + '); [ "$5" -ge 2 ] && [ "$1" -gt 0 ] && [ "$2" -eq 0 ] && [ "$3" -gt 0 ]'),
      chk('복제본 수와 전략 값은 그대로다', '[ "$(' + K + ' get deployment pct -o jsonpath=\'{.spec.replicas} {.spec.strategy.rollingUpdate.maxSurge} {.spec.strategy.rollingUpdate.maxUnavailable}\')" = "3 50% 50%" ]'),
      chk('새 ReplicaSet 이 만들려는 Pod 수를 저장했다', 'set -- $(' + RSNUM('pct') + '); [ "$(tr -d "[:space:]" < /tmp/new.txt)" = "$1" ]'),
      chk('옛 ReplicaSet 의 Ready Pod 수를 저장했다', 'set -- $(' + RSNUM('pct') + '); [ "$(tr -d "[:space:]" < /tmp/old.txt)" = "$3" ]')])
# 3
b.nt('Recreate 배포가 틀린 이미지에서 보이는 모습',
     'Deployment `batch`(복제본 2, 전략 **`Recreate`**)가 있습니다. 먼저 `kubectl rollout status` 로 처음 배포가 끝날 때까지 기다리세요.\n\n그다음 이미지를 없는 태그 `busybox:no-such-tag` 로 바꾸고 10초쯤 기다린 뒤, `batch` 에서 **Ready 인 Pod 가 몇 개인지** 읽어 숫자만 `/tmp/ready.txt` 에 저장하세요. (고치지는 마세요.) 롤링 업데이트였다면 어땠을지 생각해 보세요.',
     '이미지는 Pod 템플릿의 일부라 바꾸면 새 롤아웃이 시작됩니다. Deployment 상태에서 Ready 수를 읽을 때, Ready 가 하나도 없으면 필드 자체가 비어 있을 수 있습니다.',
     "kubectl rollout status deploy/batch -n $NS --timeout=120s\nkubectl set image deploy/batch c=busybox:no-such-tag -n $NS\nsleep 10\nkubectl get rs,pods -n $NS -l app=batch\necho 0 > /tmp/ready.txt\n\n# Recreate 는 옛 Pod 를 전부 내린 뒤 새 Pod 를 올린다. 새 Pod 가 이미지를 못 받아 뜨지 못하면 서비스할 Pod 가 0 이 된다 (롤링 업데이트라면 옛 Pod 가 남아 서비스를 이어 간다)",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: batch\n  labels:\n    app: batch\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: batch\n  strategy:\n    type: Recreate\n  template:\n    metadata:\n      labels:\n        app: batch\n    spec:\n      terminationGracePeriodSeconds: 0\n      containers:\n      - name: c\n        image: busybox\n        command: [\"sleep\", \"3600\"]\nEOF\n",
     [chk('이미지가 바뀌어 새 ReplicaSet 이 막혀 있다', 'set -- $(' + RSNUM('batch') + '); [ "$5" -ge 2 ] && [ "$1" -eq 2 ] && [ "$2" -eq 0 ]'),
      chk('전략은 Recreate 그대로다', '[ "$(' + K + ' get deployment batch -o jsonpath=\'{.spec.strategy.type}\')" = Recreate ]'),
      chk('옛 ReplicaSet 의 Pod 는 하나도 남지 않았다', 'set -- $(' + RSNUM('batch') + '); [ "$3" -eq 0 ] && [ "$4" -eq 0 ]'),
      chk('Ready 인 Pod 수를 저장했다', 'set -- $(' + RSNUM('batch') + '); [ -s /tmp/ready.txt ] && [ "$(tr -d "[:space:]" < /tmp/ready.txt)" = "$2" ]')])
# 4
b.nt('hostname 으로 부르는 DNS 이름이 풀리지 않을 때',
     'Pod `store` 는 호스트 이름 `db`, 서브도메인 `data` 로 떠 있고, Pod `client` 는 이름을 조회해 볼 임시 도구입니다. 둘이 Running 이 될 때까지 기다리세요.\n\n`kubectl exec client -- nslookup db.data.$NS.svc.cluster.local` 은 **NXDOMAIN**(없는 이름)이 나옵니다. 원인을 찾아 고치고, 같은 조회로 이 이름이 가리키는 **IP 주소**를 얻어 `/tmp/ip.txt` 에 저장하세요. (주소만. DNS 가 새 상태를 반영하는 데 몇 초 걸릴 수 있습니다.)',
     '`호스트이름.서브도메인.네임스페이스.svc...` 이름이 풀리려면 서브도메인과 같은 이름의 어떤 종류의 Service 가 그 Pod 를 골라야 합니다. 지금 있는 Service 의 이름과 Pod 의 spec 을 비교해 보세요.',
     "kubectl wait --for=condition=Ready pod/store pod/client -n $NS --timeout=120s\nkubectl exec client -n $NS -- nslookup db.data.$NS.svc.cluster.local\nkubectl get svc -n $NS\nkubectl apply -n $NS -f - <<'EOF'\napiVersion: v1\nkind: Service\nmetadata:\n  name: data\nspec:\n  clusterIP: None\n  selector:\n    app: store\nEOF\nfor i in 1 2 3 4 5 6 7 8; do kubectl exec client -n $NS -- nslookup db.data.$NS.svc.cluster.local >/dev/null 2>&1 && break; sleep 3; done\nkubectl exec client -n $NS -- nslookup db.data.$NS.svc.cluster.local | awk '/^Name:/{f=1} f&&/^Address/{print $NF; exit}' > /tmp/ip.txt\ncat /tmp/ip.txt\n\n# 있던 Service 이름은 db-hs 라 서브도메인 data 와 달랐다. 서브도메인과 같은 이름(data)의 headless Service 를 만들거나, Pod 를 subdomain: db-hs 로 다시 만들어도 된다",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: store\n  labels:\n    app: store\nspec:\n  terminationGracePeriodSeconds: 0\n  hostname: db\n  subdomain: data\n  containers:\n  - name: c\n    image: busybox\n    command: [\"sleep\", \"3600\"]\n---\napiVersion: v1\nkind: Pod\nmetadata:\n  name: client\nspec:\n  terminationGracePeriodSeconds: 0\n  containers:\n  - name: c\n    image: busybox\n    command: [\"sleep\", \"3600\"]\n---\napiVersion: v1\nkind: Service\nmetadata:\n  name: db-hs\nspec:\n  clusterIP: None\n  selector:\n    app: store\n  ports:\n  - port: 80\nEOF\n",
     [chk('store 는 호스트 이름과 서브도메인을 가진 채 떠 있다', 'H=$(' + POD('store', '{.spec.hostname}') + '); S=$(' + POD('store', '{.spec.subdomain}') + '); [ -n "$H" ] && [ -n "$S" ]'),
      chk('서브도메인과 같은 이름의 headless Service 가 Pod 를 고른다', 'H=$(' + POD('store', '{.spec.hostname}') + '); S=$(' + POD('store', '{.spec.subdomain}') + '); [ "$(' + K + ' get svc "$S" -o jsonpath=\'{.spec.clusterIP}\' 2>/dev/null)" = None ] && ' + K + ' get endpointslice -l kubernetes.io/service-name="$S" -o jsonpath=\'{.items[*].endpoints[*].hostname}\' | grep -qw "$H"'),
      chk('이름이 가리키는 Pod IP 를 저장했다', '[ -s /tmp/ip.txt ] && [ "$(tr -d "[:space:]" < /tmp/ip.txt)" = "$(' + POD('store', '{.status.podIP}') + ')" ]')])
# 5
b.nt('DNS 설정을 직접 정하기',
     'Pod **`dnscheck`**(`busybox:1.36`, `sleep 3600`)를 만드세요. 클러스터 DNS 를 쓰지 않고, 컨테이너의 `/etc/resolv.conf` 가 아래처럼 **직접 정한 값만** 갖게 해야 합니다.\n\n- 네임서버: `192.0.2.53` (예시용 주소입니다)\n- 검색 도메인: `lab.example.com`\n- `ndots` 옵션: `1`\n\nPod 가 Running 이 된 뒤 `kubectl exec` 로 `/etc/resolv.conf` 를 직접 확인해 보세요.',
     '`dnsConfig` 만 쓰면 클러스터 기본 설정에 값이 **더해질** 뿐입니다. 기본 설정을 아예 쓰지 않으려면 Pod 의 DNS 정책을 바꿔야 하고, 그 정책에서는 `dnsConfig` 에 네임서버가 꼭 있어야 합니다.',
     "kubectl apply -n $NS -f - <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: dnscheck\nspec:\n  terminationGracePeriodSeconds: 0\n  dnsPolicy: None\n  dnsConfig:\n    nameservers: [\"192.0.2.53\"]\n    searches: [\"lab.example.com\"]\n    options:\n    - name: ndots\n      value: \"1\"\n  containers:\n  - name: c\n    image: busybox:1.36\n    command: [\"sleep\", \"3600\"]\nEOF\nkubectl wait --for=condition=Ready pod/dnscheck -n $NS --timeout=120s\nkubectl exec dnscheck -n $NS -- cat /etc/resolv.conf\n\n# dnsPolicy: None 이면 쿠버네티스가 만든 기본 resolv.conf 를 쓰지 않고 dnsConfig 로 준 값만 들어간다(네임서버 하나는 필수)\n# 이 Pod 안에서는 Service 이름이 풀리지 않는다 (네임서버가 CoreDNS 가 아니므로)",
     CLEAN,
     [chk('DNS 정책과 직접 정한 값이 spec 에 들어 있다', '[ "$(' + POD('dnscheck', '{.spec.dnsPolicy}') + ')" = None ] && [ "$(' + POD('dnscheck', '{.spec.dnsConfig.nameservers[0]}') + ')" = 192.0.2.53 ] && [ "$(' + POD('dnscheck', '{.spec.dnsConfig.searches[0]}') + ')" = lab.example.com ]'),
      chk('컨테이너의 resolv.conf 에 직접 정한 값만 있다', 'R=$(' + K + ' exec dnscheck --request-timeout=8s -- cat /etc/resolv.conf 2>/dev/null); echo "$R" | grep -qx "nameserver 192.0.2.53" && echo "$R" | grep -q "^search lab.example.com" && echo "$R" | grep -Eq "ndots:1( |$)" && [ "$(echo "$R" | grep -c "^nameserver")" = 1 ] && ! echo "$R" | grep -q "cluster.local"')])
# 6
b.nt('서비스 어카운트가 끈 토큰을 Pod 에서 켜기',
     '서비스 어카운트 `robot` 은 `automountServiceAccountToken: false` 라서, 이 계정을 쓰는 Pod `plain` 에는 API 토큰이 마운트되지 않습니다. **계정은 건드리지 말고**, 같은 계정을 쓰되 토큰이 **마운트되는** Pod **`reader`**(`busybox:1.36`, `sleep 3600`)를 만드세요.\n\nRunning 이 된 뒤 `kubectl exec` 로 `/var/run/secrets/kubernetes.io/serviceaccount` 안을 확인해 보세요.',
     '같은 설정이 서비스 어카운트와 Pod 양쪽에 있을 수 있고, 양쪽이 다르면 어느 쪽이 이기는지 문서에 나와 있습니다(`kubectl explain pod.spec` 에서 필드를 찾아보세요).',
     "kubectl apply -n $NS -f - <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: reader\nspec:\n  terminationGracePeriodSeconds: 0\n  serviceAccountName: robot\n  automountServiceAccountToken: true\n  containers:\n  - name: c\n    image: busybox:1.36\n    command: [\"sleep\", \"3600\"]\nEOF\nkubectl wait --for=condition=Ready pod/reader -n $NS --timeout=120s\nkubectl exec reader -n $NS -- ls /var/run/secrets/kubernetes.io/serviceaccount\nkubectl exec plain -n $NS -- ls /var/run/secrets/kubernetes.io/serviceaccount\n\n# 서비스 어카운트가 false 여도 Pod 의 automountServiceAccountToken: true 가 이긴다. plain 쪽 ls 는 실패한다",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: v1\nkind: ServiceAccount\nmetadata:\n  name: robot\nautomountServiceAccountToken: false\n---\napiVersion: v1\nkind: Pod\nmetadata:\n  name: plain\nspec:\n  terminationGracePeriodSeconds: 0\n  serviceAccountName: robot\n  containers:\n  - name: c\n    image: busybox:1.36\n    command: [\"sleep\", \"3600\"]\nEOF\n",
     [chk('서비스 어카운트는 그대로 끈 상태다', '[ "$(' + K + ' get serviceaccount robot -o jsonpath=\'{.automountServiceAccountToken}\')" = false ]'),
      chk('reader 는 같은 계정을 쓰면서 Pod 쪽에서 켰다', '[ "$(' + POD('reader', '{.spec.serviceAccountName} {.spec.automountServiceAccountToken}') + ')" = "robot true" ]'),
      chk('reader 컨테이너 안에 토큰이 있다', K + ' exec reader --request-timeout=8s -- test -s /var/run/secrets/kubernetes.io/serviceaccount/token')])
# 7
b.nt('없는 priorityClassName 으로 거부된 Pod',
     '`/tmp/urgent.yaml` 로 Pod `urgent` 를 만들려는데 `kubectl apply` 가 거부됩니다. 직접 실행해서 오류 메시지를 읽어 보세요.\n\n우선순위 클래스는 네임스페이스 안이 아니라 **클러스터 전체** 자원이라 여기서 새로 만들 수 없습니다. 이 Pod 는 클래스 없이 **기본 우선순위**로 만들어야 하니, 시스템 클래스로 우회하지 말고 고쳐서 적용하세요. 그 Pod 의 우선순위 숫자(`spec.priority`)를 읽어 `/tmp/prio.txt` 에 저장하세요.',
     '오류 메시지에 어떤 필드의 어떤 값이 문제인지 나옵니다. 그 필드를 쓰지 않으면 기본 우선순위가 적용되고, Pod 가 만들어진 뒤 상태에서 우선순위 숫자를 읽을 수 있습니다.',
     "kubectl apply -n $NS -f /tmp/urgent.yaml\nsed -i '/priorityClassName/d' /tmp/urgent.yaml\nkubectl apply -n $NS -f /tmp/urgent.yaml\nkubectl get pod urgent -n $NS -o jsonpath='{.spec.priority}' > /tmp/prio.txt\ncat /tmp/prio.txt\n\n# 첫 apply: no PriorityClass with name high-priority was found. 우선순위 클래스를 쓰지 않으면 기본 우선순위 0 이 붙는다\n# 우선순위가 높으면 자원이 부족할 때 낮은 Pod 를 쫓아내고 먼저 뜬다. 클래스를 만드는 건 클러스터 관리자의 일이다",
     CLEAN + "cat > /tmp/urgent.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: urgent\nspec:\n  terminationGracePeriodSeconds: 0\n  priorityClassName: high-priority\n  containers:\n  - name: c\n    image: busybox:1.36\n    command: [\"sleep\", \"3600\"]\nEOF\n",
     [chk('Pod urgent 가 만들어졌다', K + ' get pod urgent -o name | grep -q urgent'),
      chk('우선순위 클래스를 쓰지 않는 기본 우선순위다', '[ -z "$(' + POD('urgent', '{.spec.priorityClassName}') + ')" ] && [ "$(' + POD('urgent', '{.spec.priority}') + ')" = 0 ]'),
      chk('우선순위 숫자를 저장했다', '[ -s /tmp/prio.txt ] && [ "$(tr -d "[:space:]" < /tmp/prio.txt)" = "$(' + POD('urgent', '{.spec.priority}') + ')" ]')])
# 8
b.choice('dnsPolicy: Default 의 뜻', 'Pod 에 `dnsPolicy: Default` 를 적었습니다. 이름만 보면 "기본값" 같지만, 실제로 일어나는 일로 맞는 것은?', '쿠버네티스가 실제로 쓰는 기본 정책은 이름이 다릅니다. 이 정책이 DNS 설정을 어디서 가져오는지 생각해 보세요.',
         ['Pod 가 뜬 노드의 DNS 설정을 그대로 물려받아, 클러스터 안 Service 이름은 풀리지 않는다', '아무것도 적지 않은 Pod 와 똑같이 CoreDNS 를 쓰고, Service 이름과 바깥 이름이 모두 풀린다', 'CoreDNS 만 써서 Service 이름은 풀리지만, 클러스터 밖 도메인은 모두 조회가 막힌다', 'Pod 안의 resolv.conf 가 비어서, 어떤 이름도 풀리지 않는다'], 0,
         '`Default` 는 "노드의 resolv.conf 를 물려받는다"는 뜻이라 클러스터 Service 이름은 풀리지 않습니다. 아무것도 적지 않았을 때의 진짜 기본값은 `ClusterFirst` 로, CoreDNS 에 먼저 묻고 클러스터 밖 이름은 위쪽 DNS 로 넘깁니다. `None` 은 모두 직접 정하는 정책입니다.')
# 9
b.fill('Pod 에서 토큰 마운트 켜기', '서비스 어카운트 `robot` 은 토큰 자동 마운트를 꺼 두었습니다. 그래도 이 Pod 만은 API 토큰이 **마운트되게** 하려고 합니다. 빈칸에 들어갈 값은?', '같은 설정이 계정과 Pod 양쪽에 있을 때 어느 쪽이 이기는지, 이 단원 6번에서 해 본 것을 떠올려 보세요.',
       'spec:\n  serviceAccountName: robot\n  automountServiceAccountToken: {0}', ['true', 'false', 'Always', 'enabled', 'mount'], [0],
       '`automountServiceAccountToken` 은 불리언이고, Pod 쪽 값이 서비스 어카운트의 값보다 우선합니다. 그래서 계정이 `false` 여도 Pod 에 `true` 를 주면 토큰이 마운트됩니다. `Always`·`enabled`·`mount` 는 이 필드가 받지 않는 값입니다.')
# 10
b.order('Recreate 배포가 진행되는 순서', 'Deployment 의 전략이 `Recreate` 일 때, Pod 템플릿의 이미지를 바꾼 뒤 일어나는 일을 시간 순서대로 놓으세요.', '이 전략은 두 버전이 동시에 떠 있는 순간이 없습니다. 어느 쪽이 완전히 사라진 뒤에야 다음이 시작되는지 생각해 보세요.',
         ['옛 ReplicaSet 의 복제본 수를 0 으로 줄인다', '새 ReplicaSet 의 복제본 수를 원하는 값으로 올린다', 'Pod 템플릿의 이미지를 새 버전으로 바꾼다', '옛 Pod 가 모두 종료될 때까지 기다린다'], [2, 0, 3, 1],
         '템플릿이 바뀌면 먼저 옛 ReplicaSet 을 0 으로 줄이고, 옛 Pod 가 **모두** 끝난 것을 확인한 뒤에야 새 ReplicaSet 을 올립니다. 그래서 중단이 생기지만, 두 버전이 함께 뜨면 안 되는 앱에는 이 방식이 안전합니다.')

if __name__ == '__main__':
    preview(b)
