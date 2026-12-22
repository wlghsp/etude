import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1434: k8s 단원 63(롤아웃·Pod 스펙·Kustomize·ConfigMap) 실습 — 퀴즈 306(Pod 스펙 필드 읽기 2/2) 자리에 둔다(최종 순서는 리드가 정한다). 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(/tmp/fill/brief.md, k8s_add.md).
# 비교한 세트: 단원 63 전부(190·304·194·305·198·306·202·307·205·308 퀴즈, 631·494·345·792·940·683·482·647·941·703·667·730·814 실습),
#   ConfigMap 실습 전체(12·236·487·499·629·645·666·682·694·712·735·791·824), 리소스(22·23·351·725·805·809), tolerations·스케줄링(26·375·809),
#   같은 회차 형제 세트 1433. DB 에서 --append-hash·tolerationSeconds·schedulingGates 를 쓰는 실습은 없었다.
#   겹치지 않게 고른 것:
#   - 1번(겹침 받아들임, 2026-12-22): 형제 세트 1432:5 의 ConfigMap 키 하나 지우기와 도구(patch)가 같다. 여기는 두 목록 비교가 중심이다.
#     694:3·824:1 은 ConfigMap 하나를 만들거나 파일로 갱신한다. 712:3 은 Secret 의 모든 키를 풀어 읽는다. 여기는 환경 둘(dev·prod)의 ConfigMap 키 목록을 비교해
#     prod 에 빠진 키는 더하고 prod 에만 남은 키는 지우되 prod 값은 지킨다(지우고 다시 만들지 않음).
#   - 2번: 482:6·647·667:3·792:7 은 kustomize configMapGenerator 의 해시 이름을 다룬다. 여기는 kustomize 없이 kubectl create configmap --append-hash 로
#     새 이름의 ConfigMap 을 만들고 Deployment 의 envFrom 이 그것을 가리키게 바꿔(옛 것은 되돌리기용으로 남김) 롤아웃한다. 채점은 같은 파일로 해시 이름을 다시 계산한다.
#   - 3번: 26:1·198 은 taint 를 견디는 toleration 을 새로 단다. 여기는 서버가 모든 Pod 에 자동으로 넣는 not-ready·unreachable(300초)을 찾아 30초로 줄인다.
#   - 4번(겹침 받아들임): 같은 회차 1430:3 처럼 init·사이드카까지 템플릿을 훑지만, 여기는 빠진 필드(limits.memory)를 찾고 LimitRange 가 Pod 에 채운 값에 속지 않는 것이 중심이다.
#   - 4번: 351·725·805 는 requests·limits 를 정하거나 고친다. 351:7 은 Pod 에 채워진 기본값을 읽는다. 여기는 Deployment 템플릿을 감사해
#     메모리 한도를 적지 않은 컨테이너(init·사이드카 포함)를 찾는다. Pod 에는 LimitRange 가 기본 한도를 채워 넣어 Pod 를 보면 틀린다.
#   - 5번: schedulingGates 는 처음이다. 라벨로 고른 Pod 의 대기 조건을 모두 지워 출발시키고 나머지는 대기로 둔다.
# 샌드박스 사실(etude-k8s, k3s v1.36.2 에서 확인 2026-12-22): busybox comm·sort 있음, kubectl go-template 의 range·index 동작.
#   kubectl patch --type merge 로 data 키에 null 을 주면 그 키가 지워진다. create configmap --append-hash --dry-run=client 로 이름만 계산할 수 있다.
#   새 Pod 에는 node.kubernetes.io/not-ready·unreachable NoExecute 300초가 자동으로 붙고, 템플릿에 같은 키를 적으면 적은 값만 남는다.
#   schedulingGates 는 지우기만 허용된다(추가는 거부). 학습자 권한(edit)으로 json patch remove 가 된다. 게이트가 남으면 STATUS 가 SchedulingGated 다.
# 이미지는 quest-images.txt 의 busybox:1.36 만 쓴다. 모든 Pod 는 grace 1초, CPU 요청 5m. 값은 실행마다 무작위이고 기대값은 /var/tmp/.lab1434/ 에 둔다.
L = '/var/tmp/.lab1434'
N = '-n "$NS"'
RES = '{requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
KV = "-o go-template='{{range $k,$v := .data}}{{$k}}={{$v}}{{\"\\n\"}}{{end}}'"


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


CLEAN = (f"rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.env {L}; mkdir -p {L}; "
         "kubectl delete deploy --all " + N + " --cascade=foreground --wait=true --timeout=90s >/dev/null 2>&1; "
         "kubectl delete pod --all " + N + " --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; "
         "kubectl delete cm app-dev app-prod " + N + " --ignore-not-found >/dev/null 2>&1; "
         "kubectl get cm " + N + " -o name 2>/dev/null | grep '^configmap/web-config' | xargs -r kubectl delete " + N + " >/dev/null 2>&1; true\n")


def setup(body):
    head = 'set -e\nrnd() { od -An -N2 -tu2 /dev/urandom | tr -d " "; }\n'
    return CLEAN + put(f'{L}/.s.sh', head + body) + f' && NS="$NS" sh {L}/.s.sh; rc=$?; rm -f {L}/.s.sh; exit $rc'


DOCS = [{"title": "ConfigMap", "url": "https://kubernetes.io/docs/concepts/configuration/configmap/"},
        {"title": "Taint 와 Toleration", "url": "https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/"},
        {"title": "Pod 스케줄링 준비(schedulingGates)", "url": "https://kubernetes.io/docs/concepts/scheduling-eviction/pod-scheduling-readiness/"}]

b = SetBuilder(1434, 'Pod 스펙·ConfigMap 손연습: 환경별 설정 키 맞추기, 해시 붙은 ConfigMap 으로 교체, 노드 장애 대기 시간, 메모리 한도 감사, 스케줄 대기 풀기',
               '설정과 Pod 스펙을 점검하고 고치는 일을 해 봅니다. dev 와 prod ConfigMap 의 키를 맞추고, 이름에 내용 해시가 붙은 새 ConfigMap 으로 Deployment 를 바꾸고, 노드가 죽었을 때 Pod 가 기다리는 시간을 줄이고, 메모리 한도를 적지 않은 컨테이너를 찾아내고, 대기 조건이 걸린 Pod 를 골라 출발시킵니다.',
               'k8s', 'k8s', 63, 137, '🔩', DOCS, 1434)
b.use_case = '환경마다 설정이 어긋났을 때, 설정을 바꿔도 되돌릴 수 있게 배포할 때, 배포 전에 Pod 스펙을 감사할 때 써요.'

# ---------- 1. dev·prod ConfigMap 키 맞추기 ----------
P1 = r'''set -- LOG_LEVEL CACHE_TTL MAX_CONN TIMEOUT_MS REGION RETRY_COUNT BATCH_SIZE QUEUE_NAME API_BASE FEATURE_SEARCH
m1=$(( $(rnd) % 10 + 1 )); m2=$(( ($m1 + $(rnd) % 9) % 10 + 1 ))
case $(( $(rnd) % 3 )) in 0) ST=LEGACY_MODE;; 1) ST=OLD_ENDPOINT;; *) ST=USE_V1_API;; esac
i=0; DA=""; PA=""
for k in "$@"; do
  i=$((i+1)); dv="dev-$(rnd)"; pv="prod-$(rnd)"
  DA="$DA --from-literal=$k=$dv"
  echo "$k=$dv" >> LAB/p1.dev
  if [ $i = $m1 ] || [ $i = $m2 ]; then echo "$k=$dv" >> LAB/p1.prod
  else PA="$PA --from-literal=$k=$pv"; echo "$k=$pv" >> LAB/p1.prod; fi
done
PA="$PA --from-literal=$ST=prod-$(rnd)"
kubectl create configmap app-dev -n "$NS" $DA >/dev/null
kubectl create configmap app-prod -n "$NS" $PA >/dev/null
sort -o LAB/p1.dev LAB/p1.dev; sort -o LAB/p1.prod LAB/p1.prod
kubectl get cm app-prod -n "$NS" -o jsonpath='{.metadata.uid}' > LAB/p1.uid
'''.replace('LAB', L)
KEYS = "-o go-template='{{range $k,$v := .data}}{{$k}}{{\"\\n\"}}{{end}}'"
b.nt('dev 와 prod 의 ConfigMap 키 맞추기',
     '같은 앱의 설정이 환경마다 ConfigMap `app-dev`, `app-prod` 로 나뉘어 있습니다. 새 버전을 prod 에 올리기 전에 보니 두 ConfigMap 의 **키 목록이 다릅니다**. prod 를 dev 와 같은 키 목록으로 맞추세요.\n\n'
     '- dev 에만 있는 키는 prod 에 **dev 의 값으로** 더합니다.\n'
     '- prod 에만 있는 키(더 이상 쓰지 않는 옛 설정)는 prod 에서 지웁니다.\n'
     '- 두 곳에 다 있는 키는 **prod 의 값을 그대로** 둡니다(환경마다 값이 다른 것이 정상입니다).\n\n'
     '`app-dev` 는 건드리지 말고, `app-prod` 는 지우고 다시 만들지 않습니다.',
     '키 목록만 뽑을 때는 `-o go-template` 에서 `{{range $k,$v := .data}}` 로 키를 하나씩 찍을 수 있고, 두 목록을 정렬해 `comm` 으로 비교하면 한쪽에만 있는 줄이 나옵니다. 키 하나를 더하거나 지울 때는 `kubectl patch configmap ... --type merge` 를 쓰고, 지울 키에는 값으로 `null` 을 줍니다. `kubectl edit` 로 고쳐도 됩니다.',
     "kubectl get cm app-dev " + KEYS + " | sort > /tmp/dev.txt\n"
     "kubectl get cm app-prod " + KEYS + " | sort > /tmp/prod.txt\n"
     "comm -23 /tmp/dev.txt /tmp/prod.txt     # dev 에만 있는 키\n"
     "comm -13 /tmp/dev.txt /tmp/prod.txt     # prod 에만 있는 키\n"
     "for k in $(comm -23 /tmp/dev.txt /tmp/prod.txt); do\n"
     "  v=$(kubectl get cm app-dev -o go-template=\"{{index .data \\\"$k\\\"}}\")\n"
     "  kubectl patch cm app-prod --type merge -p \"{\\\"data\\\":{\\\"$k\\\":\\\"$v\\\"}}\"\n"
     "done\n"
     "for k in $(comm -13 /tmp/dev.txt /tmp/prod.txt); do\n"
     "  kubectl patch cm app-prod --type merge -p \"{\\\"data\\\":{\\\"$k\\\":null}}\"\n"
     "done\n"
     "kubectl get cm app-prod " + KV + "\n\n"
     "# merge patch 는 적은 키만 바꾸고 나머지 키는 그대로 둔다. 값에 null 을 주면 그 키가 지워진다.\n"
     "# create configmap --dry-run=client -o yaml | apply 로 통째로 바꾸면 prod 값을 다시 적어 넣어야 해서 실수하기 쉽다",
     setup(P1),
     [chk('app-prod 의 키와 값이 맞다', f'[ -s {L}/p1.prod ] && [ "$(kubectl get cm app-prod ' + N + ' ' + KV + f' 2>/dev/null | sort)" = "$(cat {L}/p1.prod)" ]'),
      chk('app-dev 는 그대로다', f'[ -s {L}/p1.dev ] && [ "$(kubectl get cm app-dev ' + N + ' ' + KV + f' 2>/dev/null | sort)" = "$(cat {L}/p1.dev)" ]'),
      chk('app-prod 를 지우고 다시 만들지 않았다', '[ "$(kubectl get cm app-prod ' + N + " -o jsonpath='{.metadata.uid}' 2>/dev/null)\" = \"$(cat " + L + '/p1.uid 2>/dev/null)" ]')])

# ---------- 2. --append-hash 로 새 ConfigMap 만들어 바꾸기 ----------
P2 = r'''case $(( $(rnd) % 3 )) in 0) LV=debug;; 1) LV=warn;; *) LV=error;; esac
printf 'APP_MODE=prod\nLOG_LEVEL=%s\nSAMPLE_RATE=%s\n' $LV $(( $(rnd) % 90 + 10 )) > /tmp/web-config.env
cp /tmp/web-config.env LAB/p2.env
kubectl create configmap web-config -n "$NS" --from-literal=APP_MODE=prod --from-literal=LOG_LEVEL=info >/dev/null
cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: web}
spec:
  replicas: 2
  selector: {matchLabels: {app: web}}
  template:
    metadata: {labels: {app: web}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: [sleep, "7200"]
        envFrom: [{configMapRef: {name: web-config}}]
        resources: RES
EOF
kubectl rollout status deploy/web -n "$NS" --timeout=120s >/dev/null
'''.replace('RES', RES).replace('LAB', L)
EXP = f"kubectl create configmap web-config --from-env-file={L}/p2.env --append-hash --dry-run=client -o jsonpath='{{.metadata.name}}' 2>/dev/null"
WEBCM = "kubectl get deploy web " + N + " -o jsonpath='{.spec.template.spec.containers[0].envFrom[*].configMapRef.name}' 2>/dev/null"
b.nt('이름에 해시가 붙은 새 ConfigMap 으로 바꿔 배포하기',
     'Deployment `web` 은 ConfigMap `web-config` 를 `envFrom` 으로 통째로 환경 변수로 받습니다. 새 설정이 `/tmp/web-config.env`(`키=값` 줄)에 있습니다. 팀 규칙은 "**설정을 고치지 말고 새로 만든다**"입니다. 문제가 생기면 옛 ConfigMap 으로 바로 되돌릴 수 있게요.\n\n'
     '1. `/tmp/web-config.env` 의 각 줄이 키가 되는 새 ConfigMap 을 만들되, 이름은 `web-config` 뒤에 **내용의 해시가 자동으로 붙게** `kubectl create configmap` 의 옵션으로 만드세요.\n'
     '2. `web` 의 `envFrom` 이 그 새 ConfigMap 을 가리키게 바꾸고, 새 Pod 가 모두 준비될 때까지 기다리세요.\n\n'
     '옛 `web-config` 는 지우거나 고치지 않습니다.',
     '이름에 해시를 붙이는 옵션은 `kubectl create configmap --append-hash` 입니다. 파일의 줄마다 키를 만드는 옵션은 `--from-file` 과 다르니 `kubectl create configmap --help` 에서 env 가 들어간 옵션을 찾으세요. 만들어진 이름은 명령 출력에 나옵니다. Deployment 의 참조 이름은 `kubectl edit` 나 `kubectl patch --type json` 의 `replace` 로 바꿉니다.',
     "kubectl create configmap web-config --from-env-file=/tmp/web-config.env --append-hash\n"
     "new=$(kubectl create configmap web-config --from-env-file=/tmp/web-config.env --append-hash --dry-run=client -o jsonpath='{.metadata.name}')\n"
     "echo $new\n"
     "kubectl patch deploy web --type json -p \"[{\\\"op\\\":\\\"replace\\\",\\\"path\\\":\\\"/spec/template/spec/containers/0/envFrom/0/configMapRef/name\\\",\\\"value\\\":\\\"$new\\\"}]\"\n"
     "kubectl rollout status deploy/web --timeout=120s\n"
     "kubectl exec deploy/web -- printenv LOG_LEVEL\n\n"
     "# 해시는 내용(키와 값)으로 계산하므로 같은 내용이면 같은 이름, 내용이 바뀌면 새 이름이 된다. 이름이 바뀌니 Pod 템플릿이 바뀌고 롤아웃이 일어난다.\n"
     "# 옛 ConfigMap 이 남아 있어 kubectl rollout undo 만으로 옛 설정까지 함께 돌아간다. --from-file 로 넣으면 파일 전체가 키 하나가 된다",
     setup(P2),
     [chk('web 이 이름에 해시가 붙은 새 ConfigMap 을 가리킨다',
          'e=$(' + EXP + '); g=$(' + WEBCM + '); [ -n "$e" ] && [ "$e" != web-config ] && [ "$g" = "$e" ] && kubectl get cm "$e" ' + N + ' >/dev/null 2>&1'),
      chk('새 ConfigMap 의 내용이 파일과 같다',
          'e=$(' + EXP + '); [ -n "$e" ] && [ "$(kubectl get cm "$e" ' + N + ' ' + KV + f' 2>/dev/null | sort)" = "$(sort {L}/p2.env)" ]'),
      chk('옛 web-config 는 그대로 남아 있다',
          '[ "$(kubectl get cm web-config ' + N + ' ' + KV + ' 2>/dev/null | sort | tr "\\n" " ")" = "APP_MODE=prod LOG_LEVEL=info " ]'),
      chk('새 Pod 가 모두 준비됐고 새 값을 받았다',
          'kubectl rollout status deploy/web ' + N + ' --timeout=8s >/dev/null 2>&1 || exit 1; '
          f'w=$(grep "^LOG_LEVEL=" {L}/p2.env | cut -d= -f2); s=$(grep "^SAMPLE_RATE=" {L}/p2.env | cut -d= -f2); '
          '[ "$(kubectl exec deploy/web ' + N + ' -- sh -c \'echo $LOG_LEVEL/$SAMPLE_RATE\' 2>/dev/null)" = "$w/$s" ]')])

# ---------- 3. 노드 장애 때 기다리는 시간 줄이기 ----------
P3 = r'''cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: api}
spec:
  replicas: 1
  selector: {matchLabels: {app: api}}
  template:
    metadata: {labels: {app: api}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: [sleep, "7200"]
        resources: RES
EOF
kubectl rollout status deploy/api -n "$NS" --timeout=120s >/dev/null
'''.replace('RES', RES)
TOLS = "{range .spec.template.spec.tolerations[*]}{.key}/{.effect}/{.tolerationSeconds}{\"\\n\"}{end}"
b.nt('노드가 죽었을 때 Pod 가 기다리는 시간 줄이기',
     'Pod 가 떠 있는 노드가 응답하지 않으면, 쿠버네티스는 그 Pod 를 바로 옮기지 않고 기본으로 **300초(5분)** 를 기다린 뒤에 내보냅니다. Deployment `api` 는 장애 때 빨리 다른 노드로 옮겨 가야 해서 이 시간을 **30초**로 줄이려 합니다.\n\n'
     '`api` 의 Pod 가 **노드가 준비되지 않음(not-ready)** 과 **노드에 닿지 않음(unreachable)** 두 경우 모두 30초만 기다리게 Deployment 를 고치고, 새 Pod 가 준비될 때까지 기다리세요.',
     '이 300초는 서버가 Pod 를 만들 때 자동으로 넣는 toleration 입니다. 지금 떠 있는 Pod 를 `kubectl get pod -o yaml` 로 보고 `tolerations` 를 찾으세요. 같은 키·효과로 Pod 템플릿에 직접 적으면 기본값 대신 적은 값이 들어갑니다.',
     "kubectl get pod -l app=api -o jsonpath='{.items[0].spec.tolerations}'; echo     # 자동으로 붙은 300초짜리 둘\n"
     "kubectl patch deploy api --type merge -p '{\"spec\":{\"template\":{\"spec\":{\"tolerations\":[\n"
     "  {\"key\":\"node.kubernetes.io/not-ready\",\"operator\":\"Exists\",\"effect\":\"NoExecute\",\"tolerationSeconds\":30},\n"
     "  {\"key\":\"node.kubernetes.io/unreachable\",\"operator\":\"Exists\",\"effect\":\"NoExecute\",\"tolerationSeconds\":30}]}}}}'\n"
     "kubectl rollout status deploy/api --timeout=120s\n"
     "kubectl get pod -l app=api -o jsonpath='{.items[0].spec.tolerations}'; echo\n\n"
     "# 노드가 NotReady 거나 닿지 않으면 노드에 NoExecute taint 가 붙고, 이를 견디는 시간(tolerationSeconds)이 지나면 Pod 가 내보내진다.\n"
     "# 기본 300초는 서버(DefaultTolerationSeconds)가 템플릿에 같은 toleration 이 없을 때만 넣는다. 너무 짧게 잡으면 잠깐의 네트워크 끊김에도 Pod 가 옮겨 다닌다",
     setup(P3),
     [chk('템플릿에 not-ready 와 unreachable 을 30초 견디는 설정이 있다',
          't=$(kubectl get deploy api ' + N + " -o jsonpath='" + TOLS + "' 2>/dev/null); "
          'echo "$t" | grep -qx "node.kubernetes.io/not-ready/NoExecute/30" && echo "$t" | grep -qx "node.kubernetes.io/unreachable/NoExecute/30"'),
      chk('새 Pod 에 두 값이 30초로 들어갔고 300초짜리는 없다',
          'kubectl rollout status deploy/api ' + N + ' --timeout=8s >/dev/null 2>&1 || exit 1; '
          'for i in 1 2 3 4 5 6; do [ "$(kubectl get pods ' + N + ' -l app=api --no-headers 2>/dev/null | wc -l)" = 1 ] && break; sleep 1; done; '
          't=$(kubectl get pods ' + N + " -l app=api -o jsonpath='{range .items[*].spec.tolerations[*]}{.key}/{.tolerationSeconds}{\"\\n\"}{end}' 2>/dev/null); "
          'echo "$t" | grep -qx "node.kubernetes.io/not-ready/30" && echo "$t" | grep -qx "node.kubernetes.io/unreachable/30" && ! echo "$t" | grep -q "/300$"')])

# ---------- 4. 메모리 한도를 적지 않은 컨테이너 찾기 ----------
P4 = r'''# 컨테이너 일곱 개마다 메모리 한도를 넣을지 무작위로 정한다(빠진 것과 있는 것이 둘 이상씩)
while :; do
  M=""; c=0
  for x in 1 2 3 4 5 6 7; do b=$(( $(rnd) % 2 )); M="$M $b"; c=$((c+b)); done
  [ $c -ge 2 ] && [ $c -le 5 ] && break
done
set -- $M
lim() { if [ "$1" = 1 ]; then echo '{requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m}}'; else echo '{requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'; fi; }
W1=$(lim $1); W2=$(lim $2); A1=$(lim $3); K0=$(lim $4); K1=$(lim $5); C1=$(lim $6); C2=$(lim $7)
: > LAB/p4
[ $1 = 1 ] && echo web/app >> LAB/p4
[ $2 = 1 ] && echo web/log-agent >> LAB/p4
[ $3 = 1 ] && echo api/app >> LAB/p4
[ $4 = 1 ] && echo worker/migrate >> LAB/p4
[ $5 = 1 ] && echo worker/app >> LAB/p4
[ $6 = 1 ] && echo cache/app >> LAB/p4
[ $7 = 1 ] && echo cache/exporter >> LAB/p4
sort -o LAB/p4 LAB/p4
mk() { cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: $1}
spec:
  replicas: 1
  selector: {matchLabels: {app: $1}}
  template:
    metadata: {labels: {app: $1}}
    spec:
      terminationGracePeriodSeconds: 1
$2
EOF
}
mk web "      containers:
      - {name: app, image: busybox:1.36, command: [sleep, '7200'], resources: $W1}
      - {name: log-agent, image: busybox:1.36, command: [sleep, '7200'], resources: $W2}"
mk api "      containers:
      - {name: app, image: busybox:1.36, command: [sleep, '7200'], resources: $A1}"
mk worker "      initContainers:
      - {name: migrate, image: busybox:1.36, command: [echo, ok], resources: $K0}
      containers:
      - {name: app, image: busybox:1.36, command: [sleep, '7200'], resources: $K1}"
mk cache "      containers:
      - {name: app, image: busybox:1.36, command: [sleep, '7200'], resources: $C1}
      - {name: exporter, image: busybox:1.36, command: [sleep, '7200'], resources: $C2}"
for d in web api worker cache; do kubectl rollout status deploy/$d -n "$NS" --timeout=120s >/dev/null; done
'''.replace('LAB', L)
b.nt('메모리 한도를 적지 않은 컨테이너 찾기',
     '배포 전 점검 규칙은 "모든 컨테이너(init 컨테이너 포함)는 **Deployment 정의에 메모리 한도(`limits.memory`)를 적는다**"입니다. 이 네임스페이스의 Deployment 네 개(`web`, `api`, `worker`, `cache`)를 점검해서, 정의에 메모리 한도가 **적혀 있지 않은** 컨테이너를 `/tmp/nolimit.txt` 에 `Deployment이름/컨테이너이름` 모양(예: `web/app`)으로 한 줄에 하나씩 저장하세요.\n\n'
     '주의: 이 네임스페이스에는 기본 한도를 채워 주는 LimitRange 가 있어서, **떠 있는 Pod 를 보면** 모든 컨테이너에 메모리 한도가 있는 것처럼 보입니다.',
     'Pod 가 아니라 Deployment 의 `spec.template` 을 봅니다. Deployment 하나씩 `-o jsonpath=\'{range .spec.template.spec.containers[*]}{.name}={.resources.limits.memory}{"\\n"}{end}\'` 처럼 찍으면 한도가 없는 컨테이너는 `=` 뒤가 비어 나옵니다. `initContainers` 도 따로 봐야 합니다.',
     "for d in web api worker cache; do\n"
     "  kubectl get deploy $d -o jsonpath='{range .spec.template.spec.initContainers[*]}{.name}={.resources.limits.memory}{\"\\n\"}{end}{range .spec.template.spec.containers[*]}{.name}={.resources.limits.memory}{\"\\n\"}{end}' |\n"
     "    awk -F= -v d=$d '$2==\"\"{print d\"/\"$1}'\n"
     "done > /tmp/nolimit.txt\n"
     "cat /tmp/nolimit.txt\n"
     "kubectl get limitrange -o yaml | grep -A3 default     # Pod 에 채워지는 기본값\n\n"
     "# LimitRange 는 Pod 를 만들 때 비어 있는 requests·limits 를 채운다. 그래서 Pod 에는 값이 보여도 정의에는 없다.\n"
     "# 정의에 적지 않으면 네임스페이스마다 다른 기본값을 받으므로, 점검은 Deployment 정의를 기준으로 한다",
     setup(P4),
     [chk('/tmp/nolimit.txt 의 목록이 맞다',
          f"[ -s {L}/p4 ] && g=$(tr -d ' \\t\\r' < /tmp/nolimit.txt 2>/dev/null | grep -v '^$' | sort -u) && [ \"$g\" = \"$(cat {L}/p4)\" ]")])

# ---------- 5. 대기 조건이 걸린 Pod 출발시키기 ----------
P5 = r'''case $(( $(rnd) % 6 )) in 0) R="a b";; 1) R="a c";; 2) R="a d";; 3) R="b c";; 4) R="b d";; *) R="c d";; esac
for x in a b c d; do
  lb=waiting; case " $R " in *" $x "*) lb=ready;; esac
cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: job-$x, labels: {app: job, data: $lb}}
spec:
  terminationGracePeriodSeconds: 1
  schedulingGates: [{name: example.com/data-ready}, {name: example.com/quota-ok}]
  containers:
  - name: app
    image: busybox:1.36
    command: [sleep, "7200"]
    resources: RES
EOF
  [ $lb = ready ] && echo job-$x >> LAB/p5.ready || echo job-$x >> LAB/p5.wait
done
kubectl get pods -n "$NS" -l app=job -o jsonpath='{range .items[*]}{.metadata.name}={.metadata.uid}{"\n"}{end}' | sort > LAB/p5.uid
[ "$(grep -c . LAB/p5.uid)" = 4 ]
'''.replace('RES', RES).replace('LAB', L)
b.nt('대기 조건이 걸린 Pod 중 준비된 것만 출발시키기',
     '배치 Pod 네 개(`job-a`~`job-d`)는 만들 때부터 **스케줄링 대기 조건**이 걸려 있어서 `STATUS` 가 `SchedulingGated` 이고 노드에 배치되지 않습니다. 데이터 준비가 끝난 Pod 에는 `data=ready` 라벨이 붙어 있습니다.\n\n'
     '`data=ready` 라벨이 붙은 Pod 만 대기 조건을 **모두** 풀어 실행(`Running`)되게 하고, 나머지 Pod 는 그대로 대기시키세요. Pod 를 지우고 다시 만들지 않습니다.',
     '대기 조건은 Pod 스펙의 `schedulingGates` 목록입니다. 이 목록은 만든 뒤에 항목을 **지우는 것만** 허용됩니다. `kubectl patch pod 이름 --type json` 의 `remove` 로 목록을 지우거나 `kubectl edit` 로 지우세요. 조건이 하나라도 남으면 계속 대기합니다.',
     "kubectl get pods -l app=job -L data\n"
     "kubectl get pod job-a -o jsonpath='{.spec.schedulingGates}'; echo      # 조건이 두 개 걸려 있다\n"
     "for p in $(kubectl get pods -l app=job,data=ready -o jsonpath='{.items[*].metadata.name}'); do\n"
     "  kubectl patch pod $p --type json -p '[{\"op\":\"remove\",\"path\":\"/spec/schedulingGates\"}]'\n"
     "done\n"
     "kubectl wait --for=condition=Ready pod -l app=job,data=ready --timeout=60s\n"
     "kubectl get pods -l app=job -L data\n\n"
     "# schedulingGates 가 비기 전까지 스케줄러는 Pod 를 아예 보지 않는다(Pending 과 달리 배치 시도도 없다).\n"
     "# 외부 도구가 준비를 확인하고 조건을 하나씩 지우는 용도로 쓴다. 조건을 새로 더하는 것은 거부된다",
     setup(P5),
     [chk('Pod 를 다시 만들지 않았다',
          f'[ -s {L}/p5.uid ] && [ "$(kubectl get pods ' + N + " -l app=job -o jsonpath='{range .items[*]}{.metadata.name}={.metadata.uid}{\"\\n\"}{end}' 2>/dev/null | sort)\" = \"$(cat " + L + '/p5.uid)" ]'),
      chk('라벨이 붙은 Pod 는 대기 조건이 없고 실행 중이다',
          f'for p in $(cat {L}/p5.ready); do ok=; for i in 1 2 3 4 5 6 7 8; do '
          '[ "$(kubectl get pod $p ' + N + " -o jsonpath='{.spec.schedulingGates}|{.status.phase}' 2>/dev/null)\" = '|Running' ] && { ok=1; break; }; sleep 1; done; [ -n \"$ok\" ] || exit 1; done"),
      chk('나머지 Pod 는 아직 대기 중이다',
          f'for p in $(cat {L}/p5.wait); do '
          '[ "$(kubectl get pod $p ' + N + " -o jsonpath='{range .spec.schedulingGates[*]}{.name},{end}|{.spec.nodeName}' 2>/dev/null)\" = 'example.com/data-ready,example.com/quota-ok,|' ] || exit 1; done")])

if __name__ == '__main__':
    preview(b)
