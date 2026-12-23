import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 713: k8s 컨테이너 실행·Deployment 읽기 4 — -c 없이 보는 기본 컨테이너 정하기(default-container 주석), Deployment 의 Pod 전부에서 같은 값 모으기,
# 값을 보고 고른 환경 변수 하나만 지우기(롤아웃 한 번), 실행 중인 Pod 의 이미지만 제자리에서 바꾸기, 로그에 시각을 붙여 두 줄의 간격 읽기(--timestamps),
# 시작도 못 한 컨테이너와 127 로 끝난 컨테이너 가려 읽기, 손으로 바꾼 값이 파일 apply 때 되돌아가는 문제(파일이 기준).
# 단원 64(컨테이너 실행·재시작·Deployment 읽기)의 퀴즈 주제를 손으로 해 보는 세트. 이미지 받기는 기다리지 않는다(setup 은 busybox·nginx 이미 받은 것만 쓴다).
# 앞 세트: 483(command/args·restartPolicy·lastState·ownerReferences), 493(Job·probe·postStart·pull 정책), 496(Recreate·pause·minReadySeconds·generateName),
#   654(fieldRef·컨테이너만 재시작·emptyDir·성급한 liveness·Available), 672(RS 순서·exec 종료 코드·digest·네이티브 사이드카·selector), 695(exec 따옴표·128+N 신호·두 컨테이너 set image·Pod 없는 Deployment·run 옵션·attach). 모두 다른 각도다.
# 겹침 확인: category=k8s 의 terminal 퀘스트 제목 전체(세트 6~703)와 sibling 세트 파일(set641~set707)의 과제 제목·퀴즈 제목을 대조했다. 각 과제가 새로운 이유:
#   1 default-container: 375 는 logs -c·exec -c 로 컨테이너를 매번 지정, 487 은 logs -l --prefix. -c 를 생략할 때의 기본값을 주석으로 바꾸는 건 없음(DB·파일 모두 grep 0건).
#   2 Pod 전부에서 모으기: 487·500 은 logs/jsonpath 로 읽기, 375 는 한 Pod 안의 컨테이너. Pod 마다 exec 를 돌려 값을 모으고 이름이 비슷한 다른 Deployment 를 걸러 내는 건 없음.
#   3 env 지우기: VAR- 문법 자체는 305·666 채우기와 702:6 에 이미 있다. 여기서는 이름이 아니라 값(secret- 로 시작)을 보고 변수를 골라 지우고, 나머지 이름·값을 지키며 롤아웃을 한 번만 일으키는 것이 새 점이다.
#   4 Pod 이미지 제자리 교체: 339 는 틀린 이미지 태그를 set image 로 고치는 것(Pending/ImagePullBackOff 해소)이고 214 퀴즈는 Pod 에 set env 가 안 된다는 것만. 여기서는 정상 Pod 의 UID 가 그대로인 채 그 컨테이너만 재시작(restartCount 1)하는 점이 새롭다. 654 는 컨테이너만 재시작(프로세스를 죽여서), 230·695 는 Deployment 의 set image. Pod 의 image 필드만 열려 있고 UID 가 그대로인 건 없음.
#   5 로그 시각: 20·487 은 --tail·--prefix, 339 는 --previous, 375 는 -c·--all-containers. --timestamps 로 줄마다 찍힌 시각을 읽어 간격을 구하는 건 없음(DB·파일 grep 0건). (ConfigMap 스크립트 실행 권한은 set712 와 겹쳐 뺐다.)
#   6 시작도 못 한 컨테이너: 339·483·500 은 lastState 의 종료 코드·이유 읽기, 695 는 128+N 신호. StartError(startedAt 1970)와 sh -c 의 127 을 가르는 건 없음.
#   7 손으로 바꾼 값이 되돌아감: 666·671·694 가 가깝다(694 는 replicas 를 파일에서 빼기, 671 은 last-applied 읽기). 새 점은 손으로 바꾼 값을 버리지 않고 파일로 가져와(채택) apply 로 반영해 차이 없게 맞추는 것. 694 는 342 는 sed 로 replicas, 492·671 은 apply 방식. 손으로 set env 한 값이 파일 apply 로 사라지는 것과 파일을 기준으로 맞추는 건 없음.

K = 'kubectl -n "$NS"'
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/.s713_*; "
         + K + " delete deployment fleet fleet-canary billing catalog --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; "
         + K + " delete pod duo gate ticker job-a job-b job-c --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; "
        
         "true\n")
P = lambda n, path: K + f" get pod {n} -o jsonpath='{path}'"
D = lambda n, path: K + f" get deployment {n} -o jsonpath='{path}'"

b = SetBuilder(713, 'k8s 컨테이너 실행·Deployment 읽기 4: 기본 컨테이너 정하기, Pod 전부에서 값 모으기, 환경 변수 하나 지우기, Pod 이미지 제자리 교체, 실행 권한 없는 스크립트, 시작도 못 한 컨테이너, 파일이 기준인 배포',
               '로그와 exec 에서 -c 를 생략할 때의 기본 컨테이너를 주석으로 정하기, Deployment 의 Pod 전부에서 같은 값을 모아 이름순으로 저장하기, 실수로 들어간 환경 변수 하나만 롤아웃 한 번으로 지우기, 실행 중인 Pod 를 지우지 않고 이미지만 바꾸기, ConfigMap 으로 넣은 스크립트가 실행 권한이 없어 막힐 때 고치기, 프로세스를 시작도 못 한 컨테이너와 셸이 127 로 끝난 컨테이너를 가려 읽기, 손으로 바꾼 값이 파일을 다시 apply 하면 사라지는 문제를 파일을 기준으로 풀기를 직접 해 봅니다.',
               'k8s', 'k8s', 64, 90, '🧪',
               [{"title": "kubectl logs", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/"}, {"title": "Pod 수명 주기", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/"}, {"title": "Deployment", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"}, {"title": "kubectl set env", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_set/kubectl_set_env/"}, {"title": "ConfigMap 볼륨", "url": "https://kubernetes.io/docs/concepts/storage/volumes/#configmap"}], 713)

# 1
b.nt('-c 없이 부를 때 보이는 컨테이너 바꾸기',
     'Pod `duo` 에는 컨테이너가 둘입니다: 먼저 적힌 `proxy` 와 우리가 보고 싶은 `app`. 지금은 `kubectl logs duo` 나 `kubectl exec duo -- ...` 처럼 컨테이너 이름을 빼면 `proxy` 쪽이 나옵니다(Running 이 될 때까지 기다리세요). **Pod 를 지우거나 컨테이너 순서를 바꾸지 말고**, 컨테이너 이름을 쓰지 않아도 `app` 의 로그와 환경 변수가 나오게 하세요.',
     'kubectl 은 이름을 생략하면 Pod 에 붙은 특별한 주석을 먼저 찾아보고, 없으면 첫 번째 컨테이너를 고릅니다. 주석은 Pod 를 만든 뒤에도 붙일 수 있습니다. 주석 이름은 kubectl.kubernetes.io 로 시작합니다.',
     "kubectl wait --for=condition=Ready pod/duo -n $NS --timeout=120s\nkubectl annotate pod duo -n $NS kubectl.kubernetes.io/default-container=app\nkubectl logs duo -n $NS | tail -2\nkubectl exec duo -n $NS -- printenv WHO\n\n# default-container 주석이 있으면 logs·exec·attach 가 -c 없이도 그 컨테이너를 고른다. 주석은 Pod 를 만든 뒤에도 붙일 수 있어 Pod 가 그대로 유지된다.",
     CLEAN + "T=$(date +%s | tail -c 7); echo \"$T\" > /tmp/.s713_t\n"
     + "sed \"s/@T@/$T/g\" <<'EOF' | " + K + " apply -f - >/dev/null\napiVersion: v1\nkind: Pod\nmetadata:\n  name: duo\nspec:\n  containers:\n  - name: proxy\n    image: busybox:1.36\n    env:\n    - name: WHO\n      value: proxy-@T@\n    command: [\"sh\", \"-c\", \"while true; do echo proxy-@T@ up; sleep 5; done\"]\n  - name: app\n    image: busybox:1.36\n    env:\n    - name: WHO\n      value: app-@T@\n    command: [\"sh\", \"-c\", \"while true; do echo app-@T@ up; sleep 5; done\"]\nEOF\n"
     + K + " wait --for=condition=Ready pod/duo --timeout=90s >/dev/null 2>&1\n"
     + K + " get pod duo -o jsonpath='{.metadata.uid}' > /tmp/.s713_uid\n",
     [chk('Pod 는 처음 그대로이고 컨테이너 순서도 그대로다', 'u=$(' + P('duo', '{.metadata.uid}') + '); [ -n "$u" ] && [ "$u" = "$(cat /tmp/.s713_uid)" ] && [ "$(' + P('duo', '{.spec.containers[*].name}') + ')" = "proxy app" ]'),
      chk('컨테이너 이름 없이 로그를 부르면 app 의 로그가 나온다', 't=$(cat /tmp/.s713_t); ' + K + ' logs duo 2>/dev/null | grep -qx "app-$t up"'),
      chk('컨테이너 이름 없이 exec 를 하면 app 안에서 실행된다', 't=$(cat /tmp/.s713_t); [ "$(' + K + ' exec duo -- printenv WHO 2>/dev/null)" = "app-$t" ]')])
# 2
b.nt('Deployment 의 Pod 전부에서 같은 값 모으기',
     'Deployment `fleet`(복제본 3)의 Pod 는 시작할 때 컨테이너 안 `/tmp/id` 에 **Pod 마다 다른 값**을 한 줄 써 두었습니다(Running 이 될 때까지 기다리세요). 이 Pod 3개에서 값을 읽어 `Pod이름 값` 을 공백 하나로 이은 줄을 만들고, **Pod 이름순으로 정렬**해 내 터미널의 `/tmp/ids.txt` 에 저장하세요(3줄). 이름이 비슷한 다른 Deployment 의 Pod 가 섞이지 않게 하세요. Pod 를 지우거나 개수를 바꾸지 마세요.',
     '값은 Pod 마다 컨테이너 안에 있어서 Pod 하나씩 명령을 실행해야 합니다. 라벨로 Pod 이름 목록을 뽑아 반복문에 넣고, 이름 순서는 마지막에 정렬로 맞추세요. 이름이 fleet 으로 시작한다는 이유만으로 고르면 다른 Deployment 의 Pod 까지 잡힙니다.',
     "kubectl rollout status deployment/fleet -n $NS --timeout=120s\nfor p in $(kubectl get pods -n $NS -l app=fleet -o jsonpath='{.items[*].metadata.name}'); do\n  echo \"$p $(kubectl exec -n $NS $p -- cat /tmp/id)\"\ndone | sort > /tmp/ids.txt\ncat /tmp/ids.txt\n\n# 이름이 fleet 으로 시작한다고 grep 으로 고르면 fleet-canary 의 Pod 도 섞인다. 라벨(app=fleet)로 고르면 정확하다.",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: fleet\nspec:\n  replicas: 3\n  selector:\n    matchLabels:\n      app: fleet\n  template:\n    metadata:\n      labels:\n        app: fleet\n    spec:\n      containers:\n      - name: main\n        image: busybox:1.36\n        command: [\"sh\", \"-c\", \"cat /proc/sys/kernel/random/uuid > /tmp/id; sleep 3600\"]\n---\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: fleet-canary\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: fleet-canary\n  template:\n    metadata:\n      labels:\n        app: fleet-canary\n    spec:\n      containers:\n      - name: main\n        image: busybox:1.36\n        command: [\"sh\", \"-c\", \"cat /proc/sys/kernel/random/uuid > /tmp/id; sleep 3600\"]\nEOF\n"
     + K + " rollout status deployment/fleet --timeout=90s >/dev/null 2>&1; " + K + " rollout status deployment/fleet-canary --timeout=60s >/dev/null 2>&1\n"
     + K + " get deployment fleet -o jsonpath='{.metadata.uid}' > /tmp/.s713_uid\n",
     [chk('Deployment 는 처음 그대로이고 Pod 3개가 준비돼 있다', 'u=$(' + D('fleet', '{.metadata.uid}') + '); [ -n "$u" ] && [ "$u" = "$(cat /tmp/.s713_uid)" ] && [ "$(' + D('fleet', '{.spec.replicas} {.status.readyReplicas} {.status.replicas}') + ')" = "3 3 3" ]'),
      chk('파일이 3줄이고 줄마다 값이 두 칸이다', '[ "$(grep -c "" /tmp/ids.txt)" = 3 ] && [ "$(awk "NF==2" /tmp/ids.txt | grep -c "")" = 3 ]'),
      chk('Pod 3개의 이름과 값이 이름순으로 들어 있다', 'e=$(for p in $(' + K + " get pods -l app=fleet -o jsonpath='{.items[*].metadata.name}'); do echo \"$p $(" + K + ' exec $p -- cat /tmp/id)"; done | sort); [ -n "$e" ] && [ "$(tr -s " " < /tmp/ids.txt)" = "$e" ]')])
# 3
b.nt('실수로 들어간 환경 변수 하나만 지우기',
     'Deployment `billing`(복제본 2)의 컨테이너 환경 변수 네 개 중 하나에 **비밀 값(`secret-` 로 시작)** 이 실수로 들어가 있습니다. 그 변수 **하나만** 지우고, 나머지 세 변수는 이름과 값을 그대로 두세요. Deployment 를 지우고 다시 만들지 말고, 롤아웃은 **한 번**만 일어나야 합니다(리비전 번호가 2). 새 Pod 가 모두 준비될 때까지 기다리세요.',
     '환경 변수 목록은 `kubectl set env` 에 목록 옵션을 주어 볼 수 있습니다. 변수를 지우는 쓰기는 이름 뒤에 한 글자를 붙이는 것입니다. 이름만 보고 짐작하지 말고 값을 보고 고르세요.',
     "kubectl set env deployment/billing -n $NS --list\nkubectl set env deployment/billing -n $NS REGION_HINT-\nkubectl rollout status deployment/billing -n $NS --timeout=120s\nkubectl set env deployment/billing -n $NS --list\n\n# 이름 뒤의 - 가 그 변수를 지운다. 템플릿이 한 번 바뀌므로 롤아웃도 한 번이다. 변수 이름만으로는 어느 것이 비밀 값인지 알 수 없으니 값을 보고 고른다.",
     CLEAN + "T=$(date +%s | tail -c 7)\n"
     + "sed \"s/@T@/$T/g\" <<'EOF' | " + K + " apply -f - >/dev/null\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: billing\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: billing\n  template:\n    metadata:\n      labels:\n        app: billing\n    spec:\n      containers:\n      - name: main\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\n        env:\n        - name: APP_MODE\n          value: prod\n        - name: TOKEN_TTL\n          value: \"3600\"\n        - name: REGION_HINT\n          value: secret-@T@\n        - name: SAFE_NOTE\n          value: ok\nEOF\n"
     + K + " rollout status deployment/billing --timeout=90s >/dev/null 2>&1\n"
     + K + " get deployment billing -o jsonpath='{.metadata.uid}' > /tmp/.s713_uid\n",
     [chk('나머지 세 변수만 남았다', '[ "$(' + D('billing', '{.spec.template.spec.containers[0].env[*].name}') + ')" = "APP_MODE TOKEN_TTL SAFE_NOTE" ]'),
      chk('나머지 세 변수는 그대로다', '[ "$(' + D('billing', '{.spec.template.spec.containers[0].env[?(@.name=="APP_MODE")].value}') + ')" = prod ] && [ "$(' + D('billing', '{.spec.template.spec.containers[0].env[?(@.name=="TOKEN_TTL")].value}') + ')" = 3600 ] && [ "$(' + D('billing', '{.spec.template.spec.containers[0].env[?(@.name=="SAFE_NOTE")].value}') + ')" = ok ]'),
      chk('처음의 Deployment 이고 롤아웃이 한 번만 일어났다', 'u=$(' + D('billing', '{.metadata.uid}') + '); [ -n "$u" ] && [ "$u" = "$(cat /tmp/.s713_uid)" ] && [ "$(' + D('billing', '{.metadata.annotations.deployment\\.kubernetes\\.io/revision}') + ')" = 2 ]'),
      chk('새 Pod 2개가 모두 준비됐다', '[ "$(' + D('billing', '{.spec.replicas} {.status.updatedReplicas} {.status.readyReplicas} {.status.replicas}') + ')" = "2 2 2 2" ]')])
# 4
b.nt('실행 중인 Pod 를 지우지 않고 이미지만 바꾸기',
     'Pod `gate`(`nginx:1.26`)가 서비스 중입니다(Running 이 될 때까지 기다리세요). **Pod 를 지우거나 다시 만들지 않고** 이미지를 `nginx:1.27` 로 바꾸세요. 바꾼 뒤 컨테이너가 새 이미지로 다시 시작해 준비될 때까지 기다리세요(조금 걸릴 수 있습니다).',
     'Pod 의 스펙은 대부분 만든 뒤에 바꿀 수 없지만 몇 가지는 열려 있습니다. 그중 하나가 컨테이너의 이미지입니다. 바꾸면 kubelet 이 그 컨테이너만 새 이미지로 다시 시작합니다.',
     "kubectl wait --for=condition=Ready pod/gate -n $NS --timeout=120s\nkubectl set image pod/gate web=nginx:1.27 -n $NS\n# kubelet 이 알아채고 다시 시작하는 데 수십 초 걸릴 수 있다\nkubectl wait --for=jsonpath='{.status.containerStatuses[0].restartCount}'=1 pod/gate -n $NS --timeout=120s\nkubectl wait --for=condition=Ready pod/gate -n $NS --timeout=120s\nkubectl get pod gate -n $NS\n\n# Pod 의 image 필드는 제자리에서 바꿀 수 있다. Pod 는 그대로(UID 같음)이고 그 컨테이너만 다시 시작해 RESTARTS 가 1 오른다. 다른 필드는 막힌다.",
     CLEAN + K + " apply -f - >/dev/null <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: gate\nspec:\n  containers:\n  - name: web\n    image: nginx:1.26\nEOF\n"
     + K + " wait --for=condition=Ready pod/gate --timeout=120s >/dev/null 2>&1\n"
     + K + " get pod gate -o jsonpath='{.metadata.uid}' > /tmp/.s713_uid\n",
     [chk('Pod 가 처음 그대로다(지우고 다시 만들지 않았다)', 'u=$(' + P('gate', '{.metadata.uid}') + '); [ -n "$u" ] && [ "$u" = "$(cat /tmp/.s713_uid)" ]'),
      chk('스펙의 이미지가 요구한 버전이다', '[ "$(' + P('gate', '{.spec.containers[0].image}') + ')" = nginx:1.27 ]'),
      chk('컨테이너가 새 이미지로 다시 시작했다', 'i=$(' + P('gate', '{.status.containerStatuses[0].image}') + '); [ "${i##*:}" = 1.27 ] && [ "$(' + P('gate', '{.status.containerStatuses[0].restartCount}') + ')" = 1 ]'),
      chk('Pod 가 준비됐다', '[ "$(' + P('gate', '{.status.containerStatuses[0].ready}') + ')" = true ]')])
# 5
b.nt('로그에 시각을 붙여 두 줄의 간격 읽기',
     'Pod `ticker` 는 시작하자마자 `first-` 로 시작하는 줄을 한 번 출력하고, 잠시 뒤 `second-` 로 시작하는 줄을 출력합니다(Running 이 되고 둘 다 찍힐 때까지 기다리세요). **로그에 줄마다 시각을 붙여** 보고 두 파일을 만드세요.\n\n- `/tmp/first.txt`: `first-` 줄에 붙은 **시각 문자열 그대로**(한 단어, 예: `2026-01-01T00:00:00.123456789Z` 모양)\n- `/tmp/gap.txt`: `first-` 줄과 `second-` 줄 사이의 **간격(초)**, 가장 가까운 정수(소수점 아래는 버려도 됩니다)',
     '로그 명령에는 각 줄 앞에 그 줄이 기록된 시각을 붙이는 옵션이 있습니다. 시각은 UTC 이고 첫 칸에 붙으니 awk 로 칸을 나눠 읽으면 됩니다. 간격은 시·분·초를 초로 바꿔서 빼세요.',
     "kubectl wait --for=condition=Ready pod/ticker -n $NS --timeout=120s\nkubectl logs ticker -n $NS --timestamps\nkubectl logs ticker -n $NS --timestamps | awk '/first-/{print $1}' > /tmp/first.txt\nkubectl logs ticker -n $NS --timestamps | awk '{split(substr($1,12,8),t,\":\"); s=t[1]*3600+t[2]*60+t[3]; if($2 ~ /^first-/) a=s; if($2 ~ /^second-/) b=s} END{printf \"%d\\n\", b-a+0.5}' > /tmp/gap.txt\ncat /tmp/first.txt /tmp/gap.txt\n\n# --timestamps 는 줄마다 RFC3339 시각(UTC)을 앞에 붙인다. 초 단위로 환산해 빼면 간격이 나온다.",
     CLEAN + "T=$(date +%s | tail -c 7); echo \"$T\" > /tmp/.s713_t\n"
     + "sed \"s/@T@/$T/g\" <<'EOF' | " + K + " apply -f - >/dev/null\napiVersion: v1\nkind: Pod\nmetadata:\n  name: ticker\nspec:\n  containers:\n  - name: main\n    image: busybox:1.36\n    command: [\"sh\", \"-c\", \"echo first-@T@; sleep $(( $(od -An -N1 -tu1 /dev/urandom) % 9 + 4 )); echo second-@T@; sleep 3600\"]\nEOF\n"
     + "for i in $(seq 1 60); do " + K + " logs ticker 2>/dev/null | grep -q second- && break; sleep 2; done\n",
     [chk('Pod 가 Running 이고 두 줄이 모두 찍혔다', '[ "$(' + P('ticker', '{.status.phase}') + ')" = Running ] && ' + K + ' logs ticker 2>/dev/null | grep -q "^second-"'),
      chk('first 줄의 시각을 그대로 저장했다', 'e=$(' + K + " logs ticker --timestamps 2>/dev/null | awk '/ first-/{print $1}'); [ -n \"$e\" ] && [ \"$(tr -d \"[:space:]\" < /tmp/first.txt)\" = \"$e\" ]"),
      chk('두 줄 사이의 간격(초)이 맞다', 'd=$(' + K + " logs ticker --timestamps 2>/dev/null | awk '{split(substr($1,12,8),t,\":\"); s=t[1]*3600+t[2]*60+t[3]; if($2 ~ /^first-/) a=s; if($2 ~ /^second-/) b=s} END{printf \"%d %d\", b-a+0.5, b-a}'); g=$(tr -d \"[:space:]\" < /tmp/gap.txt); [ -n \"$g\" ] && { [ \"$g\" = \"${d% *}\" ] || [ \"$g\" = \"${d#* }\" ]; }")])
# 6
b.nt('시작도 못 한 컨테이너와 127 로 끝난 컨테이너 가려 읽기',
     'Pod 세 개 `job-a` `job-b` `job-c`(모두 재시작 정책 `Never`)가 모두 Failed 가 되었습니다. 이유는 제각각입니다. 상태를 읽어 아래 세 파일을 만드세요(Pod 이름이나 명령 이름만 한 줄로).\n\n- `/tmp/never.txt`: 컨테이너의 **프로세스를 한 번도 시작하지 못한** Pod 이름\n- `/tmp/missing.txt`: 그 Pod 의 오류 메시지가 **찾을 수 없다고 한 실행 파일 이름**\n- `/tmp/code127.txt`: 셸이 명령을 찾지 못해 **종료 코드 127** 로 끝난 Pod 이름',
     '컨테이너의 종료 상태에는 종료 코드와 reason 외에 시작 시각도 있습니다. 시작하지 못한 컨테이너는 reason 이 다르고 시작 시각이 비정상으로 나옵니다. 그 상태에는 메시지도 있어 실행하려던 파일 이름이 적혀 있습니다. 나머지 둘은 셸이 돌았고 종료 코드로 갈립니다.',
     "for p in job-a job-b job-c; do echo \"== $p\"; kubectl get pod $p -n $NS -o jsonpath='{.status.containerStatuses[0].state.terminated.reason} {.status.containerStatuses[0].state.terminated.exitCode} {.status.containerStatuses[0].state.terminated.startedAt}{\"\\n\"}{.status.containerStatuses[0].state.terminated.message}{\"\\n\"}'; done\nN=''; C=''\nfor p in job-a job-b job-c; do\n  r=$(kubectl get pod $p -n $NS -o jsonpath='{.status.containerStatuses[0].state.terminated.reason}')\n  c=$(kubectl get pod $p -n $NS -o jsonpath='{.status.containerStatuses[0].state.terminated.exitCode}')\n  [ \"$r\" = StartError ] && N=$p\n  [ \"$c\" = 127 ] && C=$p\ndone\necho \"$N\" > /tmp/never.txt\necho \"$C\" > /tmp/code127.txt\nkubectl get pod \"$N\" -n $NS -o jsonpath='{.status.containerStatuses[0].state.terminated.message}' | sed -n 's/.*exec: \"\\([^\"]*\\)\".*/\\1/p' > /tmp/missing.txt\ncat /tmp/never.txt /tmp/missing.txt /tmp/code127.txt\n\n# 실행 파일을 PATH 에서 못 찾으면 runc 가 프로세스를 만들기 전에 실패해 reason 이 StartError, 종료 코드 128, startedAt 이 1970 년이다. 셸(sh -c)이 대신 실행하면 셸은 떠서 명령을 못 찾고 127 로 끝난다.",
     CLEAN + "T=$(date +%s | tail -c 7); R=$(( T % 3 ))\n"
     + "case $R in 0) A=direct; B=shell; C=plain;; 1) A=plain; B=direct; C=shell;; *) A=shell; B=plain; C=direct;; esac\n"
     + "mk() { # 이름 종류\n  case $2 in\n    direct) CMD='[\"bakup-'$T'\", \"5\"]';;\n    shell) CMD='[\"sh\", \"-c\", \"cleanp-'$T' --now\"]';;\n    *) CMD='[\"sh\", \"-c\", \"exit 3\"]';;\n  esac\n  " + K + " apply -f - >/dev/null <<EOF\napiVersion: v1\nkind: Pod\nmetadata:\n  name: $1\nspec:\n  restartPolicy: Never\n  containers:\n  - name: main\n    image: busybox:1.36\n    command: $CMD\nEOF\n}\n"
     + "mk job-a $A; mk job-b $B; mk job-c $C\n"
     + "for i in $(seq 1 30); do n=0; for p in job-a job-b job-c; do [ \"$(" + K + " get pod $p -o jsonpath='{.status.phase}')\" = Failed ] && n=$((n+1)); done; [ $n = 3 ] && break; sleep 2; done\n",
     [chk('프로세스를 시작하지 못한 Pod 이름이 맞다', 'g=$(tr -d "[:space:]" < /tmp/never.txt); [ -n "$g" ] && [ "$(' + P('$g', '{.status.containerStatuses[0].state.terminated.reason}') + ')" = StartError ]'),
      chk('찾지 못한 실행 파일 이름이 맞다', 'g=$(tr -d "[:space:]" < /tmp/never.txt); [ -n "$g" ] && m=$(' + P('$g', '{.status.containerStatuses[0].state.terminated.message}') + ' | sed -n \'s/.*exec: "\\([^"]*\\)".*/\\1/p\'); [ -n "$m" ] && [ "$(tr -d "[:space:]" < /tmp/missing.txt)" = "$m" ]'),
      chk('종료 코드 127 로 끝난 Pod 이름이 맞다', 'g=$(tr -d "[:space:]" < /tmp/code127.txt); [ -n "$g" ] && [ "$(' + P('$g', '{.status.containerStatuses[0].state.terminated.exitCode}') + ')" = 127 ]')])
# 7
b.nt('손으로 바꾼 값이 파일 apply 로 사라질 때',
     'Deployment `catalog` 는 `/tmp/catalog.yaml` 로 배포했습니다. 장애 때 누군가 클러스터에서 직접 `LOG_LEVEL` 을 `debug` 로 바꿔 둔 상태입니다(파일에는 아직 `info`). 팀은 **`debug` 를 유지하고 복제본을 3개로** 늘리기로 했습니다. 파일을 기준으로 맞추고 `kubectl apply` 로 반영해서, 끝난 뒤 파일과 클러스터가 **차이 없이 일치**하게 하세요. Deployment 를 지우고 다시 만들지 말고, 새 Pod 가 모두 준비될 때까지 기다리세요.',
     '파일을 다시 apply 하면 파일에 적힌 값이 클러스터의 손으로 바꾼 값을 덮어씁니다. 그러니 파일에도 같은 값이 있어야 합니다. 반대로 클러스터만 바꾸면 파일과 어긋납니다. 파일을 고친 뒤에 반영하고, 차이가 남았는지는 적용 전 비교 명령으로 확인할 수 있습니다.',
     "sed -i 's/replicas: 2/replicas: 3/; s/value: info/value: debug/' /tmp/catalog.yaml\nkubectl diff -n $NS -f /tmp/catalog.yaml\nkubectl apply -n $NS -f /tmp/catalog.yaml\nkubectl rollout status deployment/catalog -n $NS --timeout=120s\nkubectl diff -n $NS -f /tmp/catalog.yaml && echo 차이 없음\n\n# 파일에만 replicas 를 고치고 apply 하면 LOG_LEVEL 이 파일의 info 로 되돌아간다. 클러스터에서만 scale 하면 파일과 어긋난다. 파일에 debug 와 3 을 모두 적고 apply 해야 한다.",
     CLEAN + "cat > /tmp/catalog.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: catalog\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: catalog\n  template:\n    metadata:\n      labels:\n        app: catalog\n    spec:\n      containers:\n      - name: main\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\n        env:\n        - name: LOG_LEVEL\n          value: info\nEOF\n"
     + K + " apply -f /tmp/catalog.yaml >/dev/null\n"
     + K + " rollout status deployment/catalog --timeout=90s >/dev/null 2>&1\n"
     + K + " set env deployment/catalog LOG_LEVEL=debug >/dev/null\n"
     + K + " rollout status deployment/catalog --timeout=90s >/dev/null 2>&1\n"
     + K + " get deployment catalog -o jsonpath='{.metadata.uid}' > /tmp/.s713_uid\n",
     [chk('파일에 debug 와 복제본 3 이 적혀 있다', 'grep -Eq "^ *replicas: *3 *$" /tmp/catalog.yaml && grep -A1 "name: LOG_LEVEL" /tmp/catalog.yaml | grep -Eq "value: *\\"?debug\\"? *$"'),
      chk('클러스터의 값이 debug 이고 복제본이 3 이다', '[ "$(' + D('catalog', '{.spec.template.spec.containers[0].env[?(@.name=="LOG_LEVEL")].value}') + ')" = debug ] && [ "$(' + D('catalog', '{.spec.replicas}') + ')" = 3 ]'),
      chk('apply 로 반영했다(마지막 적용 기록이 파일의 값과 같다)', 'l=$(' + K + ' apply view-last-applied deployment/catalog -o json 2>/dev/null | tr -d " \\n"); echo "$l" | grep -q \'"replicas":3\' && echo "$l" | grep -q \'"value":"debug"\''),
      chk('파일과 클러스터가 차이 없이 일치한다', K + ' diff -f /tmp/catalog.yaml >/dev/null 2>&1'),
      chk('처음의 Deployment 이고 새 Pod 3개가 준비됐다', 'u=$(' + D('catalog', '{.metadata.uid}') + '); [ -n "$u" ] && [ "$u" = "$(cat /tmp/.s713_uid)" ] && [ "$(' + D('catalog', '{.status.updatedReplicas} {.status.readyReplicas} {.status.replicas}') + ')" = "3 3 3" ]')])
# 8
b.choice('default-container 주석을 Pod 에 달면', 'Pod 의 컨테이너가 여러 개일 때 `app` 컨테이너를 **기본 컨테이너**로 알리는 주석을 Pod 에 달았습니다. 이 주석이 바꾸는 것으로 **알맞은** 것은?', '누가 이 주석을 읽는지, 그리고 그 주체가 하는 일이 무엇인지 생각해 보세요.',
         ['logs·exec 에서 컨테이너 이름을 생략하면 app 을 고른다', 'app 컨테이너가 다른 컨테이너보다 먼저 시작하도록 순서를 바꾼다', 'app 컨테이너가 죽으면 같은 Pod 의 다른 컨테이너도 함께 재시작한다', 'Service 의 트래픽이 app 컨테이너의 포트로만 들어가게 한다', 'Pod 의 Ready 를 app 컨테이너 하나만 기준으로 판단하게 한다'], 0,
         '이 주석은 kubectl 이 읽는 표시입니다. logs, exec, attach 같은 명령에서 `-c` 를 생략했을 때 첫 번째 컨테이너 대신 이 이름의 컨테이너를 고릅니다. 시작 순서·재시작·트래픽·Ready 판단은 kubelet 과 컨트롤러가 정하는 일이라 이 주석과 무관하고, Pod 를 새로 만들지 않아도 나중에 붙일 수 있습니다.')
# 9
b.fill('없는 명령을 셸로 실행했을 때의 종료 코드', '컨테이너의 command 가 `["sh", "-c", "cleanp --now"]` 인데 `cleanp` 라는 실행 파일은 없습니다. 셸은 돌았지만 명령을 찾지 못해 끝났습니다. 이때 컨테이너의 종료 코드는 얼마일까요?', '셸 없이 command 로 직접 실행하다 실패했을 때의 코드와는 다른 번호입니다.',
       '컨테이너가 종료 코드 {0} 로 끝났다', ['1', '126', '127', '128', '137'], [2],
       '셸은 명령을 찾지 못하면 127, 찾았지만 실행 권한이 없으면 126 으로 끝납니다. 셸 없이 `command` 로 직접 실행하다 실패하면 프로세스가 시작되기 전에 runtime 이 막아 reason `StartError` 와 종료 코드 128 이 됩니다. 137 은 SIGKILL 로 죽은 경우입니다.')
# 10
b.order('실행 중인 Pod 의 이미지를 제자리에서 바꾸고 확인하는 순서', '서비스 중인 Pod 를 **지우지 않고** 이미지만 새 버전으로 바꾸려고 합니다. 바꾸기 전에 기준을 적어 두고, 바꾼 뒤에는 컨테이너가 다시 시작할 때까지 기다린 다음에 확인하는 순서로 놓으세요.',
         '무엇과 비교하려면 어느 시점의 값이 필요한지 생각해 보세요.',
         ['`kubectl wait` 등으로 컨테이너가 새 이미지로 다시 시작해 준비될 때까지 기다린다', '`kubectl set image pod/이름` 으로 컨테이너의 이미지를 새 버전으로 바꾼다', 'Pod 의 UID 와 재시작 횟수가 처음 기록과 어떻게 달라졌는지 비교한다', 'Pod 의 UID 와 현재 이미지·재시작 횟수를 읽어 적어 둔다'], [3, 1, 0, 2],
         '먼저 UID 와 재시작 횟수를 기록해 기준을 만들고, 이미지를 바꿉니다. kubelet 이 알아채고 그 컨테이너만 다시 시작하는 데 시간이 걸리므로 준비될 때까지 기다린 뒤 비교합니다. UID 는 그대로이고 재시작 횟수만 1 늘어야 Pod 를 지우지 않고 제자리에서 바꾼 것입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''kubectl wait --for=condition=Ready pod/ticker -n $NS --timeout=120s

# 줄마다 시각을 붙여 본다. second- 줄이 아직 없으면 잠시 뒤 다시 친다
kubectl logs ticker -n $NS --timestamps

# first- 줄의 첫 칸을 그대로 적고, 두 시각의 차이를 초로 적는다
echo 2026-12-23T04:10:05.318204771Z > /tmp/first.txt
echo 7 > /tmp/gap.txt

# --timestamps 는 줄마다 RFC3339 시각(UTC)을 앞에 붙인다. 분이 넘어갔으면 분에 60 을 곱해 더한 뒤 뺀다''',
})

if __name__ == '__main__':
    preview(b)
