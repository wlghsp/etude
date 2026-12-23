import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 750: 클러스터 운영·보안 손연습 2 — 유출 토큰 폐기, apply 가 남긴 평문, Pod 안에서 API 부르기(401/403), 계정별 권한 일괄 점검(--as), 시끄러운 이웃 찾기(top), 버전·점검표, 바뀐 Secret 을 쓰는 앱만 골라 재시작.
# 겹침 점검(DB 의 k8s 터미널·선택형·채우기·순서 제목 전체 + 형제 파일 set64x~set74x 의 과제·퀴즈 제목. 단원 29 짝 세트 119/120/121/424/511/631/632/636/714 는 본문까지 읽음):
#  1 유출 토큰 폐기: 499(create token)·701(audience·수명이 정해진 토큰 + JWT 읽기)·481/683(자동 마운트)·153(토큰 위치) 은 발급·마운트만 다룸.
#      Secret 에 담긴 장수명 토큰(kubernetes.io/service-account-token)과 "내용이 같은 토큰을 가려 지우기 → 같은 계정의 다른 토큰은 살리기 → 만료 있는 새 토큰" 은 없음(grep 0건).
#  2 apply 가 남긴 평문: 645(stringData 로 평문 적기)·647(secretGenerator)·712(어노테이션 크기 한도)·671(view-last-applied 읽기)·714:7(env 평문 찾기)은 있으나,
#      Secret 을 client-side apply 하면 평문이 last-applied 어노테이션에 남고 SSA 로 바꿔도 옛 어노테이션이 남는다는 점검·정리는 없음.
#  3 Pod 안에서 API 부르기: 653(kubectl get --raw)·483/487(주인 거슬러 오르기)·487/683(토큰 마운트 확인)은 모두 kubectl 쪽. Pod 안 curl 로 401(토큰 없음)과 403(권한 없음)을 가르고 거부된 계정 이름을 읽는 것은 없음.
#  4 계정별 권한 일괄 점검: 492(can-i 한 줄)·671(can-i --list)·636(vcluster 에서 --as 로 시험)은 있으나, 이 네임스페이스의 모든 ServiceAccount 에 --as 를 돌려 표를 만드는 점검은 없음. 이름이 권한을 말해 주지 않는다는 점이 포인트.
#  5 시끄러운 이웃: 725:1(컨테이너 안의 cpu.max 와 스로틀링)·351/714(쿼터)와 달리 kubectl top 으로 CPU 를 많이 쓰는 앱을 찾아 내리는 실습은 없음(top 은 선택형 170/292 뿐).
#  6 버전·점검표: 120 은 선택형(스큐 정책), 214(선택형)는 상태 확인 설명뿐. client·server·kubelet 버전과 readyz 점검 결과를 읽어 정리하는 터미널 실습은 없음.
#  7 바뀐 Secret 을 쓰는 앱만 재시작: 682(교체 순서·새 이름으로 갈아끼우기)·735(마운트 갱신 순서)·712(ConfigMap 쓰는 Deployment 찾기)와 달리 "환경 변수로 받은 앱만 옛 값, 볼륨·다른 Secret·이미 새 값인 앱은 건드리지 않기".
# 퀴즈: 유출 토큰 폐기 방법(153 은 토큰 위치, 701 은 audience), --server-side 와 last-applied(714:9 는 --force-conflicts), 토큰 유출 대응 순서(425·492 는 다른 주제)는 겹치지 않음.
# 샌드박스 한계: 학습자는 edit 역할이라 Role·RoleBinding 을 만들 수 없어 "권한을 주고 시험"은 못 한다(그래서 4번은 읽기·점검, 1번은 토큰 폐기). kubectl debug 의 임시 컨테이너(pods/ephemeralcontainers)도 막혀 있어 쓰지 않았다.
# 이미지는 nginx(curl 있음)·busybox:1.36 만 쓴다. 쿼터(pods 12 등)를 위해 매 과제 setup 이 앞 객체를 치우고 Pod 가 사라질 때까지 기다린다.

K = 'kubectl -n "$NS"'
def sh(s): return s.replace('@K', K)

CLEAN = sh(r"""rm -f /tmp/*.txt /tmp/*.yaml /tmp/.leaked.tok /tmp/.keep.tok /tmp/.keep.name /tmp/.dep.tok /tmp/.ci.uid /tmp/.pw.old /tmp/.pw.new /tmp/.hot /tmp/.uids /tmp/.stale /tmp/.cur.uid
@K delete deploy,svc,cronjob,job,cm --all --ignore-not-found --wait=false >/dev/null 2>&1
@K delete secret --all --ignore-not-found --wait=false >/dev/null 2>&1
@K delete sa -l lab=750 --ignore-not-found --wait=false >/dev/null 2>&1
for i in $(seq 1 60); do @K delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; [ -z "$(@K get pod -o name 2>/dev/null)" ] && break; sleep 1; done
sleep 1""")

# 정답 이름은 해시로만 보관한다(채점 파일을 열어 봐도 답이 보이지 않게)
HH = 'hh() { printf %s "$1" | md5sum | cut -c1-12; }\n'

# base64url 로 된 JWT 가운데 조각 풀기 (busybox base64 는 padding 이 모자라면 바이트를 흘리므로 '=' 로 맞춘다)
PL = r"""pl() { p=$(printf '%s' "$1" | cut -d. -f2 | tr '_-' '/+'); while [ $(( ${#p} % 4 )) -ne 0 ]; do p="${p}="; done; printf '%s' "$p" | base64 -d 2>/dev/null; }
"""

# ───────────────────────── 1: 유출된 토큰 폐기
TOKSETUP = sh(r"""mk() {
  printf 'apiVersion: v1\nkind: Secret\nmetadata:\n  name: %s\n  labels: {lab: "750"}\n  annotations:\n    kubernetes.io/service-account.name: %s\ntype: kubernetes.io/service-account-token\n' "$1" "$2" | kubectl apply -n "$NS" -f - >/dev/null 2>&1
}
for s in ci-bot deploy-bot; do printf 'apiVersion: v1\nkind: ServiceAccount\nmetadata:\n  name: %s\n  labels: {lab: "750"}\n' "$s" | kubectl apply -n "$NS" -f - >/dev/null 2>&1; done
mk ci-token-a ci-bot; mk ci-token-b ci-bot; mk deploy-token deploy-bot
for s in ci-token-a ci-token-b deploy-token; do
  for i in $(seq 1 30); do [ -n "$(@K get secret $s -o jsonpath='{.data.token}' 2>/dev/null)" ] && break; sleep 0.5; done
done
tok() { @K get secret "$1" -o jsonpath='{.data.token}' | base64 -d; }
n=$(date +%s)
if [ $((n % 2)) -eq 0 ]; then L=ci-token-a; P=ci-token-b; else L=ci-token-b; P=ci-token-a; fi
printf '%s' "$(tok $L)" > /tmp/leaked-token.txt
cp /tmp/leaked-token.txt /tmp/.leaked.tok
printf '%s' "$(tok $P)" > /tmp/.keep.tok
printf '%s' "$P" > /tmp/.keep.name
printf '%s' "$(tok deploy-token)" > /tmp/.dep.tok
@K get sa ci-bot -o jsonpath='{.metadata.uid}' > /tmp/.ci.uid
true""")
S1 = CLEAN + "\n" + TOKSETUP
WHO = lambda tok: f'kubectl --token="{tok}" auth whoami -o jsonpath=\'{{.status.userInfo.username}}\' 2>/dev/null'

# ───────────────────────── 2: apply 가 어노테이션에 남긴 평문
LEAKSETUP = sh(r"""o=$(date +%s%N | md5sum | cut -c1-10); w=$(date +%s%N | md5sum | cut -c11-20)
OLD="pw-$o"; NEW="pw-$w"
printf '%s' "$OLD" > /tmp/.pw.old; printf '%s' "$NEW" > /tmp/.pw.new
cat > /tmp/db-secret.yaml <<EOF
apiVersion: v1
kind: Secret
metadata:
  name: db-cred
type: Opaque
stringData:
  username: app
  password: $OLD
EOF
@K apply -f /tmp/db-secret.yaml >/dev/null 2>&1
sed -i "s/$OLD/$NEW/" /tmp/db-secret.yaml
true""")
S2 = CLEAN + "\n" + LEAKSETUP
B64 = lambda f: '$(printf %s "$' + f + '" | base64 | tr -d "\\n")'
YAML = K + ' get secret db-cred -o yaml 2>/dev/null'

# ───────────────────────── 3: Pod 안에서 API 서버 부르기
APISETUP = sh(r"""h=$(date +%s%N | md5sum | cut -c1-4)
printf 'apiVersion: v1\nkind: ServiceAccount\nmetadata:\n  name: rep-%s\n  labels: {lab: "750"}\n' "$h" | kubectl apply -n "$NS" -f - >/dev/null 2>&1
cat > /tmp/probe.yaml <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: probe
spec:
  serviceAccountName: rep-$h
  containers:
  - name: app
    image: nginx
EOF
@K apply -f /tmp/probe.yaml >/dev/null 2>&1
@K wait --for=condition=Ready pod/probe --timeout=90s >/dev/null 2>&1
true""")
S3 = CLEAN + "\n" + APISETUP
APIEXP = lambda n: f"sed -n '{n}p' /tmp/api.txt | tr -d ' \\r'"

# ───────────────────────── 4: 계정별 권한 일괄 점검
SASETUP = sh(r"""n=$(date +%s)
set -- admin ops-admin secret-reader deployer backup monitoring reader cluster-admin
i=0
while [ $i -lt 4 ]; do
  idx=$(( (n + i * 2) % 8 + 1 ))
  name=$(eval echo \${$idx})
  printf 'apiVersion: v1\nkind: ServiceAccount\nmetadata:\n  name: %s\n  labels: {lab: "750"}\n' "$name" | kubectl apply -n "$NS" -f - >/dev/null 2>&1
  i=$((i + 1))
done
true""")
S4 = CLEAN + "\n" + SASETUP
MATRIX = (K + ' get sa -o jsonpath=\'{range .items[*]}{.metadata.name}{"\\n"}{end}\' | while read sa; do '
          'r=$(kubectl auth can-i get secrets --as="system:serviceaccount:$NS:$sa" -n "$NS" 2>/dev/null); echo "$sa $r"; done | sort')

# ───────────────────────── 5: 시끄러운 이웃
NOISYSETUP = sh(r"""n=$(date +%s)
i=$((n % 4))
set -- orders orders-sync search mailer
hot=$(eval echo \${$((i + 1))})
hh() { printf %s "$1" | md5sum | cut -c1-12; }
printf '%s' "$(hh "$hot")" > /tmp/.hot
mkdep() {
  cmd='while :; do case $LOAD in hot) i=1;; light) j=0; while [ $j -lt 3000 ]; do j=$((j+1)); done; sleep 1;; *) sleep 1;; esac; done'
  load=idle; [ "$1" = "$hot" ] && load=hot; [ "$1" = orders-sync ] && [ "$load" = idle ] && load=light
  cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null 2>&1
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $1
spec:
  replicas: 1
  selector:
    matchLabels: {app: $1}
  template:
    metadata:
      labels: {app: $1}
    spec:
      containers:
      - name: main
        image: busybox:1.36
        command: ["sh", "-c", '$cmd']
        env: [{name: LOAD, value: $load}]
        resources: {limits: {cpu: 150m}}
EOF
}
for d in orders orders-sync search mailer; do mkdep $d; done
for d in orders orders-sync search mailer; do @K rollout status deploy/$d --timeout=90s >/dev/null 2>&1; done
for i in $(seq 1 80); do
  p=$(@K get pod -l app="$hot" -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
  v=$(@K top pod "$p" --no-headers 2>/dev/null | awk '{print $2}')
  case "$v" in [1-9][0-9][0-9]m|[1-9][0-9][0-9][0-9]m) break ;; esac
  sleep 1
done
: > /tmp/.uids
for d in orders orders-sync search mailer; do
  [ "$d" = "$hot" ] && continue
  echo "$(hh $d) $(@K get pod -l app=$d -o jsonpath='{.items[0].metadata.uid}')" >> /tmp/.uids
done
true""")
S5 = CLEAN + "\n" + NOISYSETUP
NAMES5 = 'orders orders-sync search mailer'

# ───────────────────────── 6: 버전·점검표
S6 = CLEAN
MINOR = lambda s: f"printf %s {s} | tr -dc '0-9'"
SERVER = "kubectl get --raw /version | grep '\"minor\"' | tr -dc '0-9'"
CLIENT = "kubectl version --client -o yaml | grep 'minor:' | tr -dc '0-9'"
KUBELET = (K.replace(' -n "$NS"', '') + " get nodes -o jsonpath='{range .items[*]}{.status.nodeInfo.kubeletVersion}{\"\\n\"}{end}' "
           "| cut -d. -f2 | sort -n | tail -n 1")
ETCD = "kubectl get --raw '/readyz?verbose' | grep 'etcd ok' | head -n 1 | grep -c '\\[+\\]'"
HLINE = lambda n: f"sed -n '{n}p' /tmp/health.txt | awk '{{print $2}}' | tr -d ' \\r'"

# ───────────────────────── 7: 바뀐 Secret 을 쓰는 앱만 재시작
STALESETUP = sh(r"""n=$(date +%s)
t=$(date +%s%N | md5sum | cut -c1-8)
mksec() { kubectl create secret generic "$1" -n "$NS" --from-literal=password="$2" --dry-run=client -o yaml | kubectl apply -n "$NS" -f - >/dev/null 2>&1; }
mkdep() {
  # $1 이름, $2 Secret, $3 env|vol
  if [ "$3" = env ]; then
    X='        env:
        - name: DB_PASS
          valueFrom: {secretKeyRef: {name: '$2', key: password}}'
  else
    X='        volumeMounts: [{name: s, mountPath: /etc/db, readOnly: true}]
      volumes:
      - name: s
        secret: {secretName: '$2'}'
  fi
  cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null 2>&1
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $1
spec:
  replicas: 1
  selector:
    matchLabels: {app: $1}
  template:
    metadata:
      labels: {app: $1}
    spec:
      containers:
      - name: main
        image: nginx
$X
EOF
}
waitall() { for d in "$@"; do @K rollout status deploy/$d --timeout=90s >/dev/null 2>&1; done; }
mksec db-pass "old-$t"; mksec cache-pass "cache-$t"
set -- billing worker reports mailer
i=$((n % 4))
a=$(eval echo \${$((i + 1))}); b=$(eval echo \${$(( (i + 1) % 4 + 1 ))})
hh() { printf %s "$1" | md5sum | cut -c1-12; }
printf '%s %s' "$(hh "$a")" "$(hh "$b")" > /tmp/.stale
mkdep gateway db-pass vol; mkdep cache cache-pass env; mkdep "$a" db-pass env; mkdep "$b" db-pass env
waitall gateway cache "$a" "$b"
mksec db-pass "new-$t"
for d in billing worker reports mailer; do
  [ "$d" = "$a" ] || [ "$d" = "$b" ] || mkdep "$d" db-pass env
done
waitall billing worker reports mailer
: > /tmp/.uids
for d in gateway cache billing worker reports mailer; do
  [ "$d" = "$a" ] || [ "$d" = "$b" ] || echo "$(hh $d) $(@K get pod -l app=$d -o jsonpath='{.items[0].metadata.uid}')" >> /tmp/.uids
done
true""")
S7 = CLEAN + "\n" + STALESETUP
CURPW = '$(' + K + ' get secret db-pass -o jsonpath=\'{.data.password}\' | base64 -d)'

b = SetBuilder(750, '클러스터 운영·보안 손연습: 유출된 토큰 폐기, apply 가 남긴 평문, Pod 안에서 API 부르기, 계정별 권한 점검, 시끄러운 이웃 찾기, 바뀐 Secret 을 쓰는 앱만 재시작',
               '운영자가 보안·장애 상황에서 실제로 하는 일을 네임스페이스 안에서 손으로 해 봅니다. Secret 에 담긴 서비스 어카운트 토큰이 유출됐을 때 그 토큰만 폐기하고 새 토큰 받기, apply 가 어노테이션에 남긴 평문 비밀번호 지우기, Pod 안에서 API 서버를 직접 불러 401 과 403 을 가려 읽기, 모든 서비스 어카운트의 권한을 --as 로 한꺼번에 점검하기, kubectl top 으로 CPU 를 독차지하는 앱 찾아 내리기, client·server·kubelet 버전과 API 서버 점검 결과 읽기, 비밀번호가 바뀐 뒤 옛 값을 들고 있는 앱만 골라 재시작하기를 합니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 29, 90, '🔐',
               [{"title": "서비스 어카운트 토큰", "url": "https://kubernetes.io/docs/reference/access-authn-authz/service-accounts-admin/"}, {"title": "서비스 어카운트 관리", "url": "https://kubernetes.io/docs/concepts/security/service-accounts/"}, {"title": "서버 쪽 적용(server-side apply)", "url": "https://kubernetes.io/docs/reference/using-api/server-side-apply/"}, {"title": "kubectl auth", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_auth/"}, {"title": "Pod 안에서 API 접근", "url": "https://kubernetes.io/docs/tasks/run-application/access-api-from-pod/"}, {"title": "API 서버 헬스 엔드포인트", "url": "https://kubernetes.io/docs/reference/using-api/health-checks/"}, {"title": "버전 차이 정책", "url": "https://kubernetes.io/releases/version-skew-policy/"}], 750)

# 1
b.nt('채팅에 붙여넣어진 서비스 어카운트 토큰 폐기하기',
     'CI 계정 `ci-bot` 의 토큰이 실수로 채팅에 올라갔고, 그 내용이 `/tmp/leaked-token.txt` 에 있습니다. 이 네임스페이스에는 토큰을 담아 둔 Secret 이 여럿 있습니다.\n\n① **유출된 그 토큰만** 쓸 수 없게 하세요. `ci-bot` 계정이 쓰는 **다른 토큰**과 다른 계정(`deploy-bot`)의 토큰은 계속 써야 하고, 계정을 지웠다 다시 만드는 것도 안 됩니다.\n② `ci-bot` 용 **새 토큰**을 `/tmp/new-token.txt` 에 저장하세요. 이번에는 **만료 시간이 있는** 토큰이어야 합니다.',
     '토큰을 `--token` 으로 주고 지금 누구로 인증되는지 물어볼 수 있습니다. 토큰이 어느 Secret 에서 나왔는지는 Secret 의 내용과 토큰을 견주어 보면 됩니다. 새 토큰은 Secret 에 담지 않고 발급받는 방식이 따로 있습니다.',
     'L=$(cat /tmp/leaked-token.txt)\nkubectl --token="$L" auth whoami       # ci-bot 계정 토큰\nkubectl get secret -o custom-columns=NAME:.metadata.name,TYPE:.type\nfor s in ci-token-a ci-token-b; do [ "$(kubectl get secret $s -o jsonpath=\'{.data.token}\' | base64 -d)" = "$L" ] && kubectl delete secret $s; done   # 내용이 같은 Secret(실행마다 a 또는 b)\nkubectl create token ci-bot > /tmp/new-token.txt\n\n# 이 방식의 토큰은 Secret 안에 들어 있는 동안만 유효하다. Secret 을 지우면 그 토큰만 폐기되고(몇 초 걸릴 수 있다) 계정과 권한은 그대로다. create token 으로 받은 토큰은 기본 1시간 뒤 만료된다',
     S1, [chk('유출된 토큰이 담긴 Secret 이 지워졌거나 바뀌어 더는 통하지 않는 상태다', PL + 'L=$(cat /tmp/.leaked.tok); s=$(pl "$L" | grep -o \'"kubernetes.io/serviceaccount/secret.name":"[^"]*"\' | cut -d\'"\' -f4); [ -n "$s" ] && [ "$(' + K + ' get secret "$s" -o jsonpath=\'{.data.token}\' 2>/dev/null | base64 -d 2>/dev/null)" != "$L" ]'),
          chk('같은 계정의 다른 토큰은 아직 통한다', 'T=$(cat /tmp/.keep.tok); [ "$(' + K + ' get secret "$(cat /tmp/.keep.name)" -o jsonpath=\'{.data.token}\' 2>/dev/null | base64 -d 2>/dev/null)" = "$T" ] && [ "$(' + WHO('$T') + ')" = "system:serviceaccount:$NS:ci-bot" ]'),
          chk('다른 계정의 토큰도 그대로다', 'T=$(cat /tmp/.dep.tok); [ "$(' + K + ' get secret deploy-token -o jsonpath=\'{.data.token}\' 2>/dev/null | base64 -d 2>/dev/null)" = "$T" ] && [ "$(' + WHO('$T') + ')" = "system:serviceaccount:$NS:deploy-bot" ]'),
          chk('ci-bot 계정은 지워졌다 다시 만들어지지 않았다', '[ -s /tmp/.ci.uid ] && [ "$(' + K + ' get sa ci-bot -o jsonpath=\'{.metadata.uid}\' 2>/dev/null)" = "$(cat /tmp/.ci.uid)" ]'),
          chk('새 토큰으로 ci-bot 계정으로 인증된다', 'T=$(tr -d " \\r\\n" < /tmp/new-token.txt 2>/dev/null); [ -n "$T" ] && [ "$T" != "$(cat /tmp/.leaked.tok)" ] && [ "$(' + WHO('$T') + ')" = "system:serviceaccount:$NS:ci-bot" ]'),
          chk('새 토큰에는 만료 시간이 있다', PL + 'T=$(tr -d " \\r\\n" < /tmp/new-token.txt 2>/dev/null); [ -n "$T" ] && pl "$T" | grep -q \'"exp":[0-9]\'')])
# 2
b.nt('apply 가 어노테이션에 남긴 평문 비밀번호 지우기',
     '`db-cred` Secret 의 비밀번호를 바꾸는 중입니다. `/tmp/db-secret.yaml` 에는 **새 비밀번호**가 적혀 있고, 클러스터의 `db-cred` 에는 이전 값이 들어 있습니다.\n\n새 비밀번호로 바꾸되, 보안팀이 `kubectl get secret db-cred -o yaml` 출력을 자주 공유하므로 **그 출력 어디에도 이전 비밀번호가 보이면 안 되고, 새 비밀번호도 평문으로 보이면 안 됩니다.** (`data` 안의 base64 로 된 값은 정상입니다. `username` 키도 그대로 있어야 합니다)',
     '`data` 말고 `metadata` 쪽을 살펴보세요. apply 가 나중을 위해 무언가를 적어 둡니다. 같은 방식으로 한 번 더 apply 하면 어떻게 되는지도 생각해 보세요.',
     "kubectl get secret db-cred -o yaml | head -20          # metadata.annotations 에 last-applied-configuration 이 있고 이전 비밀번호가 평문으로 들어 있다\nkubectl replace -f /tmp/db-secret.yaml                 # replace 는 파일 내용으로 통째로 바꾸고 last-applied 를 만들지 않는다\nkubectl get secret db-cred -o yaml\n\n# kubectl apply 는 적용한 파일 전체(stringData 의 평문 포함)를 kubectl.kubernetes.io/last-applied-configuration 어노테이션에 저장한다. 같은 파일을 다시 apply 하면 새 값이 그 어노테이션에 남는다.\n# 다른 길: kubectl annotate secret db-cred kubectl.kubernetes.io/last-applied-configuration- 로 어노테이션을 지운 뒤 apply --server-side. (이미 그 어노테이션이 있는 Secret 에 서버 쪽 적용만 하면 kubectl 이 어노테이션을 새 내용으로 갱신해 새 평문이 남는다. 없는 상태에서 서버 쪽 적용을 하면 만들지 않는다)",
     S2, [chk('비밀번호가 새 값으로 바뀌었다', '[ -s /tmp/.pw.new ] && [ "$(' + K + ' get secret db-cred -o jsonpath=\'{.data.password}\' 2>/dev/null | base64 -d 2>/dev/null)" = "$(cat /tmp/.pw.new)" ]'),
          chk('이전 비밀번호가 출력 어디에도 없다(평문도 base64 도)', 'o=$(cat /tmp/.pw.old); ob=' + B64('o') + '; y=$(' + YAML + '); [ -n "$y" ] && ! printf %s "$y" | grep -qF -e "$o" -e "$ob"'),
          chk('새 비밀번호가 평문으로 보이지 않는다', 'w=$(cat /tmp/.pw.new); y=$(' + YAML + '); [ -n "$y" ] && ! printf %s "$y" | grep -qF "$w"'),
          chk('username 키는 그대로 있다', '[ "$(' + K + ' get secret db-cred -o jsonpath=\'{.data.username}\' 2>/dev/null | base64 -d 2>/dev/null)" = app ]')])
# 3
b.nt('Pod 안에서 API 서버를 부르면: 401 과 403',
     'Pod `probe`(nginx, `curl` 이 들어 있습니다)가 어떤 서비스 어카운트로 돌고 있습니다. Pod 안에서 API 서버를 직접 불러 보세요. 주소는 Pod 안의 환경 변수(`KUBERNETES_SERVICE_HOST`·`KUBERNETES_SERVICE_PORT`)에, 인증서·토큰은 `/var/run/secrets/kubernetes.io/serviceaccount/` 에 있습니다.\n\n`GET /api/v1/namespaces/$NS/pods` 를 요청하고 결과를 `/tmp/api.txt` 에 **세 줄**로 저장하세요. (`$NS` 는 터미널의 네임스페이스 이름입니다)\n1. 토큰 **없이** 요청했을 때 HTTP 상태 코드\n2. Pod 의 토큰으로 요청했을 때 HTTP 상태 코드\n3. 2번 응답의 메시지가 "거부했다"고 말하는 사용자 이름 전체',
     '`kubectl exec` 로 Pod 안에서 curl 을 실행합니다. 인증서는 `--cacert`, 토큰은 `Authorization: Bearer` 헤더로 줍니다. 상태 코드만 받는 옵션과 본문을 받는 옵션을 각각 쓰세요.',
     'cat > /tmp/api.sh <<\'EOF\'\nS=/var/run/secrets/kubernetes.io/serviceaccount\nU=https://$KUBERNETES_SERVICE_HOST:$KUBERNETES_SERVICE_PORT/api/v1/namespaces/$(cat $S/namespace)/pods\ncurl -s -o /dev/null -w \'%{http_code}\\n\' --cacert $S/ca.crt $U\ncurl -s -o /dev/null -w \'%{http_code}\\n\' --cacert $S/ca.crt -H "Authorization: Bearer $(cat $S/token)" $U\ncurl -s --cacert $S/ca.crt -H "Authorization: Bearer $(cat $S/token)" $U | grep -o \'system:serviceaccount:[^\\\\"]*\' | head -n 1\nEOF\nkubectl exec -i probe -- sh < /tmp/api.sh > /tmp/api.txt\ncat /tmp/api.txt\n\n# 401 Unauthorized: 누구인지 모르겠다(토큰 없음·만료). 403 Forbidden: 누군지는 알지만 권한이 없다. 메시지에 계정 이름(system:serviceaccount:네임스페이스:이름)이 나온다',
     S3, [chk('토큰 없는 요청의 상태 코드가 맞다', '[ "$(' + APIEXP(1) + ')" = 401 ]'),
          chk('토큰이 있는 요청의 상태 코드가 맞다', '[ "$(' + APIEXP(2) + ')" = 403 ]'),
          chk('거부된 사용자 이름이 Pod 가 쓰는 계정과 같다', 'sa=$(' + K + ' get pod probe -o jsonpath=\'{.spec.serviceAccountName}\'); [ -n "$sa" ] && [ "$(' + APIEXP(3) + ')" = "system:serviceaccount:$NS:$sa" ]')])
# 4
b.nt('이름이 아니라 권한으로 확인하기: Secret 을 읽을 수 있는 계정',
     '이 네임스페이스에는 서비스 어카운트가 여럿 있습니다. 이름에 `admin` 이 들어 있다고 정말 관리자 권한이 있는지는 이름만으로 알 수 없습니다.\n\n**모든** 서비스 어카운트(`default`, 학습자 계정 `learner` 포함)에 대해 **이 네임스페이스의 Secret 을 읽을 수 있는지**(`get`) 확인해 `/tmp/perm.txt` 에 한 줄에 하나씩 `계정이름 yes` 또는 `계정이름 no` 로 저장하세요. (계정 이름은 `system:serviceaccount:...` 가 아니라 짧은 이름만)',
     '목록은 서비스 어카운트를 나열하는 명령으로 받고, 계정마다 그 계정인 척 권한을 묻는 옵션을 쓰세요. 반복문이 편합니다.',
     'for sa in $(kubectl get sa -o jsonpath=\'{.items[*].metadata.name}\'); do echo "$sa $(kubectl auth can-i get secrets --as=system:serviceaccount:$NS:$sa)"; done | tee /tmp/perm.txt\n\n# 이름과 달리 권한은 RoleBinding 이 정한다. 이 네임스페이스에서 yes 인 계정은 학습자 계정(learner) 하나뿐이다. --as 는 이 네임스페이스의 서비스 어카운트만 가능하다(다른 사용자·다른 네임스페이스 계정은 Forbidden. edit 역할이 이 네임스페이스 서비스 어카운트의 impersonate 를 포함한다)',
     S4, [chk('목록이 있다', '[ -s /tmp/perm.txt ]'),
          chk('모든 계정의 판정이 실제와 같다', 'want=$(' + MATRIX + '); got=$(awk \'NF>=2 {print $1, $2}\' /tmp/perm.txt | sort -u); [ -n "$want" ] && [ "$got" = "$want" ]')])
# 5
b.nt('CPU 를 독차지하는 앱 찾아 내리기',
     '네임스페이스에 Deployment 네 개(`orders`, `orders-sync`, `search`, `mailer`)가 떠 있는데, 이 중 하나가 CPU 를 혼자 거의 다 쓰고 있다는 알림이 왔습니다.\n\n그 앱의 **Deployment 이름**을 `/tmp/noisy.txt` 에 저장하고, 그 Deployment 는 지우지 말고 **Pod 만 0개로 내리세요**. 나머지 세 앱은 그대로 돌고 있어야 합니다.',
     'Pod 별 CPU·메모리 사용량을 보는 명령이 있고, 정렬 옵션도 있습니다. Pod 이름과 Deployment 이름이 비슷한 것에 주의하세요.',
     "kubectl top pods --sort-by=cpu      # 맨 위 Pod 가 CPU 를 가장 많이 쓴다\np=$(kubectl top pods --no-headers --sort-by=cpu | head -n 1 | awk '{print $1}')\nd=$(kubectl get pod $p -o jsonpath='{.metadata.labels.app}')      # orders / orders-sync 처럼 비슷한 이름은 라벨로 확인한다\necho $d > /tmp/noisy.txt\nkubectl scale deploy/$d --replicas=0\n\n# top 은 metrics-server 가 모은 최근 사용량이라 새로 뜬 Pod 는 몇십 초 뒤부터 나온다\n# 네 앱의 명령은 같고 환경 변수(LOAD) 하나로만 부하가 갈린다. yaml 을 읽어 LOAD 값으로 찾아도 정상 변형이다",
     S5, [chk('이름을 저장했고 CPU 를 독차지하던 앱과 같다', HH + '[ -s /tmp/noisy.txt ] && [ "$(hh "$(tr -d " \\r\\n" < /tmp/noisy.txt)")" = "$(cat /tmp/.hot)" ]'),
          chk('그 Deployment 는 남아 있고 Pod 가 0개다', HH + 'f=0; for d in ' + NAMES5 + '; do [ "$(hh $d)" = "$(cat /tmp/.hot)" ] && [ "$(' + K + ' get deploy "$d" -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = 0 ] && f=1; done; [ $f -eq 1 ]'),
          chk('나머지 앱은 그대로 돌고 있다', HH + 'c=0; for d in ' + NAMES5 + '; do [ "$(hh $d)" = "$(cat /tmp/.hot)" ] && continue; u=$(grep "^$(hh $d) " /tmp/.uids | cut -d" " -f2); [ -n "$u" ] && [ "$(' + K + ' get deploy "$d" -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = 1 ] && [ "$(' + K + ' get pod -l app="$d" -o jsonpath=\'{.items[*].metadata.uid}\' 2>/dev/null)" = "$u" ] && c=$((c + 1)); done; [ $c -eq 3 ]')])
# 6
b.nt('클러스터 상태 점검표 쓰기: 버전과 API 서버 점검',
     '운영 점검 전에 클러스터의 버전과 API 서버 상태를 한눈에 정리합니다. `/tmp/health.txt` 에 **다섯 줄**로 저장하세요. 각 줄은 `이름 값` 형식입니다.\n\n```\nserver 서버(API 서버)의 마이너 버전 숫자 (예: 1.30 이면 30)\nclient 이 터미널 kubectl 의 마이너 버전 숫자\nkubelet 노드 kubelet 의 마이너 버전 숫자 (노드가 여럿이면 가장 높은 것)\nskew kubectl 이 서버와 마이너 버전 한 칸 이내로 지원 범위면 yes, 아니면 no\netcd API 서버가 스스로 보고하는 점검 항목 중 etcd 의 결과 (ok 또는 failed)\n```',
     '버전은 클라이언트와 서버를 함께 보여 주는 명령과 API 서버의 `/version` 경로로, 노드 쪽은 노드 정보의 kubelet 버전 필드로 볼 수 있습니다. 점검 항목은 API 서버의 준비 상태 경로에 자세히 보기 옵션을 붙이면 나옵니다.',
     'kubectl version -o yaml | grep -E \'minor|gitVersion\'\ns=$(kubectl get --raw /version | grep \'"minor"\' | tr -dc 0-9)\nc=$(kubectl version --client -o yaml | grep \'minor:\' | tr -dc 0-9)\nk=$(kubectl get nodes -o jsonpath=\'{range .items[*]}{.status.nodeInfo.kubeletVersion}{"\\n"}{end}\' | cut -d. -f2 | sort -n | tail -n 1)\nd=$((s - c)); [ $d -lt 0 ] && d=$((0 - d)); if [ $d -le 1 ]; then w=yes; else w=no; fi\ne=failed; kubectl get --raw \'/readyz?verbose\' | grep -q \'^\\[+\\]etcd ok\' && e=ok\nprintf \'server %s\\nclient %s\\nkubelet %s\\nskew %s\\netcd %s\\n\' "$s" "$c" "$k" "$w" "$e" > /tmp/health.txt\ncat /tmp/health.txt\n\n# kubectl 은 서버와 ±1 마이너까지 지원한다. kubelet 은 API 서버보다 새 버전이면 안 된다. /readyz?verbose 의 \'[+]etcd ok\' 가 etcd 연결 점검이다',
     S6, [chk('server 줄이 맞다', '[ "$(' + HLINE(1) + ')" = "$(' + SERVER + ')" ] && sed -n 1p /tmp/health.txt | grep -q "^server"'),
          chk('client 줄이 맞다', '[ "$(' + HLINE(2) + ')" = "$(' + CLIENT + ')" ] && sed -n 2p /tmp/health.txt | grep -q "^client"'),
          chk('kubelet 줄이 맞다', '[ "$(' + HLINE(3) + ')" = "$(' + KUBELET + ')" ] && sed -n 3p /tmp/health.txt | grep -q "^kubelet"'),
          chk('skew 줄이 맞다', 's=$(' + SERVER + '); c=$(' + CLIENT + '); d=$((s - c)); [ $d -lt 0 ] && d=$((0 - d)); if [ $d -le 1 ]; then w=yes; else w=no; fi; [ "$(' + HLINE(4) + ')" = "$w" ] && sed -n 4p /tmp/health.txt | grep -q "^skew"'),
          chk('etcd 줄이 맞다', '[ "$(' + ETCD + ')" = 1 ] && [ "$(' + HLINE(5) + ')" = ok ] && sed -n 5p /tmp/health.txt | grep -q "^etcd"')])
# 7
b.nt('비밀번호를 바꾼 뒤 옛 값을 들고 있는 앱만 재시작하기',
     'Secret `db-pass` 의 비밀번호가 방금 새 값으로 바뀌었습니다. 이 Secret 을 쓰는 앱이 여럿 있는데, **환경 변수 `DB_PASS` 로 받은 앱은 시작할 때 읽은 값을 계속 들고 있습니다.** 어떤 앱은 바뀌기 전에, 어떤 앱은 바뀐 뒤에 떴습니다.\n\n옛 값을 들고 있는 앱**만** 새 값을 쓰도록 다시 시작하세요. 이미 새 값을 쓰는 앱, 파일로 마운트해 쓰는 앱(`gateway`), 다른 Secret(`cache-pass`)을 쓰는 앱(`cache`)은 **재시작하면 안 됩니다.** Secret 자체는 건드리지 마세요. 재시작한 앱이 다 뜰 때까지 기다린 뒤 끝내세요.',
     '앱마다 Pod 가 언제 시작했는지와 Secret 이 언제 바뀌었는지를 견주거나, 각 Pod 가 들고 있는 값을 직접 읽어 현재 Secret 값과 견줄 수 있습니다. 재시작은 Deployment 단위로 롤아웃을 다시 일으키는 명령이 있습니다.',
     'new=$(kubectl get secret db-pass -o jsonpath=\'{.data.password}\' | base64 -d)\nfor d in billing worker reports mailer; do echo "$d $(kubectl exec deploy/$d -- printenv DB_PASS)"; done     # new 와 다른 값을 들고 있는 앱이 옛 값\nfor d in billing worker reports mailer; do [ "$(kubectl exec deploy/$d -- printenv DB_PASS)" = "$new" ] || { kubectl rollout restart deploy/$d; stale="$stale $d"; }; done\nfor d in $stale; do kubectl rollout status deploy/$d --timeout=90s; done\n\n# 환경 변수는 컨테이너가 시작할 때 한 번만 읽는다. 볼륨으로 마운트한 Secret 은 kubelet 이 몇십 초 안에 파일을 갱신해 주므로 재시작이 필요 없다',
     S7, [chk('Secret 은 새 값 그대로다', K + ' get secret db-pass -o jsonpath=\'{.data.password}\' | base64 -d | grep -q "^new-"'),
          chk('옛 값을 들고 있던 앱이 모두 새 값을 쓴다', HH + 'c=0; for d in billing worker reports mailer; do grep -q "$(hh $d)" /tmp/.stale || continue; ' + K + ' rollout status deploy/$d --timeout=8s >/dev/null 2>&1 || exit 1; v=$(' + K + ' exec deploy/$d -- printenv DB_PASS 2>/dev/null); [ "$v" = "' + CURPW + '" ] || exit 1; c=$((c + 1)); done; [ $c -eq 2 ]'),
          chk('재시작하지 않아도 되는 앱은 그대로다', HH + 'c=0; for d in billing worker reports mailer gateway cache; do u=$(grep "^$(hh $d) " /tmp/.uids | cut -d" " -f2); [ -z "$u" ] && continue; [ "$(' + K + ' get pod -l app="$d" -o jsonpath=\'{.items[*].metadata.uid}\' 2>/dev/null)" = "$u" ] || exit 1; c=$((c + 1)); done; [ $c -eq 4 ]')])
# 8
b.choice('토큰이 든 Secret 으로 만든 토큰이 유출됐을 때', '`kubernetes.io/service-account-token` 타입의 Secret 에 담아 둔 서비스 어카운트 토큰이 유출됐습니다. 계정과 계정에 연결된 권한은 계속 써야 하고 다른 토큰은 건드리고 싶지 않습니다. 가장 알맞은 폐기 방법은?', '이 토큰이 어디에 저장되어 있고 서버가 무엇과 견주어 확인하는지 생각해 보세요.',
         ['계정에 연결된 RoleBinding 을 지우면 토큰도 함께 무효가 된다', '아무것도 안 해도 Secret 안의 토큰은 한 시간 뒤 만료된다', '서비스 어카운트의 이름을 바꿔 옛 이름으로 온 토큰을 거절한다', '토큰이 든 Secret 을 지워 그 토큰만 더는 통하지 않게 한다'], 3,
         '이 방식의 토큰에는 만료가 없고, 서버는 요청에 실린 토큰이 **Secret 에 들어 있는 값과 같은지**를 확인합니다. 그래서 그 Secret 을 지우면(몇 초 걸릴 수 있음) 그 토큰만 폐기되고 계정·권한·다른 토큰은 그대로입니다. RoleBinding 을 지우면 권한만 사라질 뿐 토큰은 계속 계정으로 인증되고(`auth whoami` 가 통과), 서비스 어카운트 이름은 바꿀 수 없으며, 한 시간 만료는 `kubectl create token` 으로 받은 토큰의 기본 수명이지 Secret 에 담긴 토큰이 아닙니다.')
# 9
b.fill('평문이 어노테이션에 남지 않게 적용하기', 'Secret 파일의 `stringData` 평문이 `kubectl.kubernetes.io/last-applied-configuration` 어노테이션에 기록되지 않도록, **처음 만드는 Secret** 을 적용하려 합니다. 빈칸에 알맞은 옵션은?', '서버가 필드 소유권을 관리하는 적용 방식을 떠올려 보세요.',
       'kubectl apply {0} -f db-secret.yaml', ['--server-side', '--force', '--prune', '--validate=false', '--overwrite=false'], [0],
       '기본(클라이언트 쪽) `apply` 는 적용한 파일 전체를 `last-applied-configuration` 어노테이션에 저장해 `stringData` 의 평문이 그대로 남습니다. `--server-side` 는 서버가 필드 소유권으로 추적하므로 이 어노테이션을 만들지 않습니다. 다만 이미 client-side apply 로 만든 Secret 에 서버 쪽 적용을 하면 kubectl 이 있던 어노테이션을 새 내용으로 갱신하므로, 그 경우에는 어노테이션을 먼저 지워야 합니다. `--force` 는 삭제 후 재생성, `--prune` 은 파일에 없는 리소스 정리, `--validate=false` 는 스키마 검사 생략이라 이 문제와 무관합니다.')
# 10
b.order('토큰 유출 사고 대응 순서', '서비스 어카운트 토큰 하나가 유출됐습니다. 어느 계정의 토큰인지 알기 전에는 아무것도 폐기하지 않고, 새 토큰은 옛 토큰이 막힌 것을 확인한 뒤에만 발급합니다. 순서대로 놓으세요.', '무엇을 폐기하는지 알아야 하고, 막혔는지는 폐기한 다음에 봅니다.',
         ['새 토큰이 같은 계정으로 인증되는지 확인한다', '만료 시간이 있는 새 토큰을 발급한다', '유출된 토큰이 든 Secret 만 삭제한다', '옛 토큰으로 요청해 거부되는지 확인한다', '유출된 토큰으로 어느 계정인지 확인한다'], [4, 2, 3, 1, 0],
         '먼저 유출된 토큰이 누구 것인지 확인해야 어떤 Secret 을 지울지 정할 수 있습니다. 그 Secret 만 지우고(계정과 다른 토큰은 그대로), 옛 토큰이 거부되는 것을 확인한 뒤에 만료 있는 새 토큰을 발급해야 합니다. 폐기를 확인하기 전에 새 토큰을 나눠 주면 옛 토큰이 살아 있는 채로 일이 진행될 수 있습니다. 마지막으로 새 토큰이 같은 계정으로 인증되는지 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''# 맨 위 Pod 가 CPU 를 가장 많이 쓴다
kubectl top pods --sort-by=cpu

# orders 와 orders-sync 처럼 이름이 비슷하니 app 라벨로 어느 Deployment 의 것인지 확인한다
kubectl get pods --show-labels

echo orders-sync > /tmp/noisy.txt
kubectl scale deploy/orders-sync --replicas=0
kubectl get deploy

# top 은 metrics-server 가 모은 최근 사용량이라 새로 뜬 Pod 는 몇십 초 뒤부터 나온다''',
    6: EX + '''# Client Version 과 Server Version 의 가운데 숫자가 마이너 버전이다
kubectl version

# VERSION 칸이 노드 kubelet 의 버전이다
kubectl get nodes

# [+]etcd ok 면 ok, [-]etcd failed 면 failed 다
kubectl get --raw '/readyz?verbose' | grep etcd

# kubectl 과 서버의 마이너 버전 차이가 1 이하면 skew 는 yes 다
cat > /tmp/health.txt <<'EOF'
server 31
client 30
kubelet 31
skew yes
etcd ok
EOF

# kubectl 은 서버와 ±1 마이너까지 지원한다. kubelet 은 API 서버보다 새 버전이면 안 된다''',
})

if __name__ == '__main__':
    preview(b)
