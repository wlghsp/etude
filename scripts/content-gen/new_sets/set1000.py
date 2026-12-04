import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1000: k8s 단원 29(클러스터 운영·보안) 쉬운 실습 — 권한(RBAC)을 직접 써 보기. 퀴즈 119(RBAC 읽기)·511(RBAC 판단) 뒤에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 단원 29 는 퀴즈 4세트에 쉬운 실습이 632 하나뿐이고, RBAC 실습은 심화(750·805·818)뿐이다.
#   번호 1000~1019 는 실습 비중 보강 세트용(코디네이터 2026-12-04).
# 학습 계정은 자기 네임스페이스에 edit 권한이라 Role·RoleBinding 을 서버에 만들 수 없다(docs/specs/spec_k8s_session_permissions.md).
#   그래서 매니페스트를 파일로 쓰고 `--dry-run=client` 로 확인하게 하고, 채점도 파일을 kubectl 로 해석해 본다. ServiceAccount·Pod 는 실제로 만든다.
# 비교한 세트: 750(토큰 폐기·Pod 안에서 API·계정별 권한 점검, 심화), 805(Forbidden 으로 최소 권한 요청서, 심화), 818(필요 없는 토큰, 심화),
#   636:퀴즈(auth can-i·whoami 빈칸), 632(Pod Security).
# 새 각도: 지금 내가 누구인지(auth whoami), Role 만들기(create role --dry-run), ServiceAccount 에 연결하는 RoleBinding,
#   apiGroups 실수 고치기, ServiceAccount 를 붙이고 토큰 자동 마운트 끄기, 스크립트의 Forbidden 한 줄에서 동사·리소스 읽기.
# 이미지는 busybox:1.36 만 쓴다. 모든 Pod 는 terminationGracePeriodSeconds 1, CPU 요청 5m.

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt /tmp/*.yaml /tmp/*.sh /var/tmp/.lab_answer; "
         "kubectl delete pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1; "
         "kubectl delete sa ci-bot " + N + " --ignore-not-found >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

def jp(f, path):
    return "kubectl create --dry-run=client -f " + f + " -o jsonpath='" + path + "' 2>/dev/null"

def words(f, path):
    return "$(" + jp(f, path) + " | tr ' ' '\\n' | sort | tr '\\n' ' ')"

DEPLOY_ROLE = """cat > /tmp/deploy-role.yaml <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: deploy-scaler
rules:
- apiGroups: [""]
  resources: ["deployments"]
  verbs: ["get", "list", "patch"]
EOF"""

# 6: 배포 스크립트. 허용되는 명령 사이에 무작위로 하나, 학습 계정에게 금지된 명령이 끼어 있다
SCRIPT = """i=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 3 ))
case $i in
  0) bad='kubectl get secrets -n kube-system'; ans='list secrets';;
  1) bad='kubectl create namespace tmp-review'; ans='create namespaces';;
  2) bad='kubectl get persistentvolumes'; ans='list persistentvolumes';;
esac
echo "$ans" > /var/tmp/.lab_answer
cat > /tmp/deploy.sh <<EOF
set -x
kubectl get pods
kubectl get configmaps
$bad
kubectl get deployments
EOF"""

b = SetBuilder(1000, 'k8s 권한(RBAC) 직접 써 보기: 지금 내 계정, Role 만들기, ServiceAccount 에 연결, apiGroups 고치기, 토큰 안 붙이기, Forbidden 읽기',
               '퀴즈에서 읽은 Role·RoleBinding·ServiceAccount 를 직접 다뤄 봅니다. 지금 쓰는 계정을 확인하고, 읽기 전용 Role 과 그것을 ServiceAccount 에 연결하는 RoleBinding 을 파일로 쓰고, 틀린 apiGroups 를 고치고, Pod 에 ServiceAccount 를 붙이되 토큰은 넣지 않고, 스크립트가 낸 Forbidden 오류에서 무엇이 막혔는지 읽습니다. 실습 계정은 Role 을 서버에 만들 수 없어서 Role·RoleBinding 은 `--dry-run=client` 로 확인합니다.',
               'k8s', 'k8s', 29, 0, '🔐',
               [{"title": "RBAC 인가", "url": "https://kubernetes.io/docs/reference/access-authn-authz/rbac/"}, {"title": "ServiceAccount 설정", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/"}, {"title": "kubectl auth", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_auth/"}], 1000)
b.use_case = '앱이나 배포 도구에 줄 최소 권한을 Role·RoleBinding 으로 써서 요청하거나, Forbidden 오류에서 무엇이 모자란지 읽을 때 써요.'

# 1
b.nt('지금 내 계정 확인하기',
     '이 터미널의 kubectl 이 어떤 계정으로 API 서버에 들어가는지 확인하고, 그 사용자 이름(`system:serviceaccount:` 로 시작)을 `/tmp/whoami.txt` 에 적으세요.',
     '`kubectl auth whoami` 가 API 서버가 알아본 내 이름을 보여 줍니다. `-o jsonpath` 로 이름만 뽑을 수 있습니다.',
     "kubectl auth whoami\nkubectl auth whoami -o jsonpath='{.status.userInfo.username}' > /tmp/whoami.txt\ncat /tmp/whoami.txt\n\n# system:serviceaccount:네임스페이스:이름 모양이면 ServiceAccount 토큰으로 들어온 것이다. 권한 문제를 볼 때는 '나는 누구인가'부터 확인한다",
     CLEAN,
     [chk('이름을 저장했다', '[ -s /tmp/whoami.txt ]'),
      chk('API 서버가 알아본 내 이름과 같다',
          'e=$(kubectl auth whoami -o jsonpath=\'{.status.userInfo.username}\' 2>/dev/null); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/whoami.txt)" = "$e" ]')])

# 2
b.nt('읽기 전용 Role 쓰기',
     'Pod 를 읽기만 하는 Role `pod-reader` 의 매니페스트를 `/tmp/role.yaml` 로 만드세요. 허용 동작은 `get`, `list`, `watch` 셋이고 리소스는 `pods` 하나입니다. 이 계정은 Role 을 서버에 만들 수 없으니 파일로만 만들고 `kubectl create --dry-run=client -f /tmp/role.yaml` 로 문법을 확인하세요.',
     '직접 YAML 을 써도 되고, `kubectl create role` 에 `--verb`·`--resource` 를 주고 `--dry-run=client -o yaml` 로 파일을 뽑아도 됩니다.',
     "kubectl create role pod-reader --verb=get,list,watch --resource=pods --dry-run=client -o yaml > /tmp/role.yaml\ncat /tmp/role.yaml\nkubectl create --dry-run=client -f /tmp/role.yaml\n\n# pods 는 core 그룹이라 apiGroups 가 \"\" (빈 문자열)이다. 이 파일을 클러스터 관리자에게 넘겨 적용을 요청한다",
     CLEAN,
     [chk('Role pod-reader 다', '[ "$(' + jp('/tmp/role.yaml', '{.kind}/{.metadata.name}') + ')" = Role/pod-reader ]'),
      chk('규칙이 하나이고 core 그룹의 pods 다',
          '[ "$(' + jp('/tmp/role.yaml', '{range .rules[*]}x{end}') + ')" = x ] && [ "$(' + jp('/tmp/role.yaml', '{.rules[0].resources[*]}') + ')" = pods ] && '
          'g=$(kubectl create --dry-run=client -f /tmp/role.yaml -o json 2>/dev/null | tr -d " \\n" | grep -o \'"apiGroups":\\[[^]]*\\]\'); [ "$g" = \'"apiGroups":[""]\' ]'),
      chk('동작은 get·list·watch 셋뿐이다', '[ "' + words('/tmp/role.yaml', '{.rules[0].verbs[*]}') + '" = "get list watch " ]')])

# 3
b.nt('ServiceAccount 에 Role 연결하기',
     '이 네임스페이스의 ServiceAccount `ci-bot` 에 Role `pod-reader` 를 연결하는 RoleBinding `read-pods` 의 매니페스트를 `/tmp/binding.yaml` 로 만드세요. 서버에 적용하지 말고 `--dry-run=client` 로 확인만 합니다. 지금 네임스페이스 이름은 `$NS` 환경 변수에 있습니다.',
     '`kubectl create rolebinding` 에 `--role` 과 `--serviceaccount=네임스페이스:이름` 을 주고 `--dry-run=client -o yaml` 로 파일을 뽑을 수 있습니다.',
     "kubectl create rolebinding read-pods --role=pod-reader --serviceaccount=$NS:ci-bot --dry-run=client -o yaml > /tmp/binding.yaml\ncat /tmp/binding.yaml\n\n# subjects 의 ServiceAccount 에는 namespace 를 꼭 적는다. roleRef 는 만든 뒤 바꿀 수 없어서, 다른 Role 로 바꾸려면 RoleBinding 을 지우고 새로 만든다",
     CLEAN,
     [chk('RoleBinding read-pods 다', '[ "$(' + jp('/tmp/binding.yaml', '{.kind}/{.metadata.name}') + ')" = RoleBinding/read-pods ]'),
      chk('Role pod-reader 를 가리킨다', '[ "$(' + jp('/tmp/binding.yaml', '{.roleRef.kind}/{.roleRef.name}') + ')" = Role/pod-reader ]'),
      chk('이 네임스페이스의 ci-bot 에 준다', '[ "$(' + jp('/tmp/binding.yaml', '{.subjects[0].kind}/{.subjects[0].namespace}/{.subjects[0].name}') + ')" = "ServiceAccount/$NS/ci-bot" ]')])

# 4
b.nt('apiGroups 실수 고치기',
     '`/tmp/deploy-role.yaml` 의 Role `deploy-scaler` 는 Deployment 를 읽고 고치는(patch) 권한을 주려고 만들었는데, 적용해도 Deployment 에 대해 계속 Forbidden 이 납니다. 원인을 찾아 파일을 고치세요. 동작(verbs)과 리소스 이름은 그대로 둡니다.',
     'Deployment 는 core 그룹이 아닙니다. `kubectl api-resources | grep deployments` 의 APIVERSION 열을 보세요.',
     "kubectl api-resources | grep -w deployments\nsed -i 's/apiGroups: \\[\"\"\\]/apiGroups: [\"apps\"]/' /tmp/deploy-role.yaml\ncat /tmp/deploy-role.yaml\nkubectl create --dry-run=client -f /tmp/deploy-role.yaml\n\n# deployments 는 apps/v1 이라 apiGroups 가 apps 다. \"\" 그룹에는 deployments 라는 리소스가 없어서 문법은 맞아도 아무것도 허용하지 않는다",
     CLEAN + "\n" + DEPLOY_ROLE,
     [chk('API 그룹이 Deployment 의 그룹이다', '[ "$(' + jp('/tmp/deploy-role.yaml', '{.rules[0].apiGroups[*]}') + ')" = apps ]'),
      chk('리소스와 동작은 그대로다', '[ "$(' + jp('/tmp/deploy-role.yaml', '{.rules[0].resources[*]}') + ')" = deployments ] && [ "' + words('/tmp/deploy-role.yaml', '{.rules[0].verbs[*]}') + '" = "get list patch " ]')])

# 5
b.nt('ServiceAccount 를 붙이고 토큰은 넣지 않기',
     'ServiceAccount `ci-bot` 을 만들고, 이 계정으로 도는 Pod `ci` 를 만드세요(이미지 `busybox:1.36`, 명령 `sleep 3600`). 이 Pod 는 API 서버를 부르지 않으니 토큰이 Pod 안에 자동으로 들어가지 않게 하세요.',
     '`kubectl create serviceaccount` 로 만들고, Pod 스펙에서 `serviceAccountName` 과 `automountServiceAccountToken` 을 정합니다. 만든 뒤 Pod 안의 `/var/run/secrets/kubernetes.io/serviceaccount` 가 없는지 보세요.',
     "kubectl create serviceaccount ci-bot\ncat <<'EOF' | kubectl apply -f -\napiVersion: v1\nkind: Pod\nmetadata:\n  name: ci\nspec:\n  serviceAccountName: ci-bot\n  automountServiceAccountToken: false\n  terminationGracePeriodSeconds: 1\n  containers:\n  - name: main\n    image: busybox:1.36\n    command: [sleep, \"3600\"]\n    " + RES + "\nEOF\nkubectl wait --for=condition=ready pod/ci --timeout=60s\nkubectl exec ci -- ls /var/run/secrets/kubernetes.io/serviceaccount\n\n# 마지막 줄은 'No such file or directory' 가 맞다. 토큰이 필요 없는 Pod 에 토큰을 넣지 않으면 Pod 가 뚫려도 API 를 부를 수 없다",
     CLEAN,
     [chk('ServiceAccount ci-bot 이 있다', 'kubectl get sa ci-bot ' + N + ' >/dev/null 2>&1'),
      chk('Pod ci 가 ci-bot 으로 돈다', '[ "$(kubectl get pod ci ' + N + ' -o jsonpath=\'{.spec.serviceAccountName}\' 2>/dev/null)" = ci-bot ] && kubectl wait --for=condition=ready pod/ci ' + N + ' --timeout=20s >/dev/null 2>&1'),
      chk('Pod 안에 토큰이 없다', '! kubectl exec ci ' + N + ' -- ls /var/run/secrets/kubernetes.io/serviceaccount/token >/dev/null 2>&1 && [ "$(kubectl get pod ci ' + N + ' -o jsonpath=\'{.spec.automountServiceAccountToken}\' 2>/dev/null)" = false ]')])

# 6
b.nt('Forbidden 한 줄에서 막힌 것 읽기',
     '배포 스크립트 `/tmp/deploy.sh` 를 `sh /tmp/deploy.sh` 로 돌리면 한 줄이 Forbidden 으로 실패합니다. 오류 메시지에서 막힌 **동작과 리소스**를 읽어 `/tmp/forbidden.txt` 에 `동작 리소스` 모양으로 한 줄 적으세요. 예: `delete pods`',
     'Forbidden 메시지는 `cannot 동작 resource "리소스"` 모양으로 무엇이 막혔는지 알려 줍니다.',
     "sh /tmp/deploy.sh 2>&1 | grep -i forbidden\nsh /tmp/deploy.sh 2>&1 | sed -n 's/.*cannot \\([a-z]*\\) resource \"\\([a-z]*\\)\".*/\\1 \\2/p' > /tmp/forbidden.txt\ncat /tmp/forbidden.txt\n\n# 이 동작·리소스(그리고 API 그룹·네임스페이스)가 권한을 요청할 때 Role 에 적을 내용이다. 필요한 것만 요청하는 것이 최소 권한이다",
     CLEAN + "\n" + SCRIPT,
     [chk('한 줄을 저장했다', '[ "$(grep -c . /tmp/forbidden.txt 2>/dev/null)" = 1 ]'),
      chk('막힌 동작과 리소스가 맞다', '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t" " " < /tmp/forbidden.txt | sed "s/^ //; s/ $//")" = "$(cat /var/tmp/.lab_answer)" ]')])

b.choice('Role 과 ClusterRole',
         '팀 네임스페이스 `team-a` 안에서만 ConfigMap 을 읽게 하고 싶습니다. 가장 알맞은 조합은 무엇일까요?',
         '권한이 미치는 범위를 생각해 보세요.',
         ['team-a 에 Role 과 RoleBinding 을 만든다', 'ClusterRole 과 ClusterRoleBinding 을 만든다', 'team-a 에 Role 을 만들고 ClusterRoleBinding 으로 연결한다', 'ServiceAccount 만 만들면 기본으로 읽을 수 있다'], 0,
         'Role 과 RoleBinding 은 한 네임스페이스 안에서만 효력이 있습니다. ClusterRoleBinding 은 클러스터 전체에 주므로 너무 넓고, ClusterRoleBinding 은 Role 을 가리킬 수 없습니다. 새 ServiceAccount 에는 기본 권한이 거의 없습니다.')

b.fill('Deployment 권한의 API 그룹',
       'Deployment 를 다루는 Role 규칙입니다. 빈칸에 들어갈 API 그룹을 고르세요.',
       '`kubectl api-resources` 의 APIVERSION 열에서 슬래시 앞부분입니다.',
       'rules: [{apiGroups: ["{0}"], resources: ["deployments"], verbs: ["get", "patch"]}]',
       ['apps', 'core', 'batch', 'extensions'], [0],
       'deployments 는 `apps/v1` 이라 그룹이 `apps` 입니다. core 그룹은 이름이 아니라 빈 문자열 `""` 로 적고, `batch` 는 Job·CronJob 의 그룹, `extensions` 는 오래전에 없어진 그룹입니다.')

b.order('앱에 최소 권한을 주는 순서',
        '앱이 Pod 목록을 읽어야 합니다. 앱 전용 ServiceAccount 를 만들고, 필요한 동작만 담은 Role 을 만들고, RoleBinding 으로 둘을 잇고, 마지막으로 Pod 에 그 ServiceAccount 를 붙입니다.',
        '설명에 적힌 순서대로 카드를 놓으세요.',
        ['RoleBinding 으로 ServiceAccount 와 Role 을 잇는다', 'Pod 스펙에 serviceAccountName 을 적는다', 'get·list 만 담은 Role 을 만든다', '앱 전용 ServiceAccount 를 만든다'], [3, 2, 0, 1],
        '주체(ServiceAccount)와 권한(Role)을 먼저 만들고, RoleBinding 으로 잇고, Pod 가 그 계정을 쓰게 합니다. 앱마다 따로 계정을 두면 한 앱이 뚫려도 다른 앱 권한까지 새지 않습니다.')

if __name__ == '__main__':
    preview(b)
