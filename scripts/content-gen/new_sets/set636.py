import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 636: RBAC 손연습 (k8s-isolated). 근거: docs/specs/spec_k8s_isolated_labs.md, gap_k8s.md 필수(RBAC 손연습 1/2·2/2·상황집).
# 학습자는 문제마다 새 vcluster 의 관리자다(2026-11-24 로컬 확인: Role·RoleBinding·ServiceAccount·auth can-i --as 가능, 호스트는 안 보임).
# 511(RBAC 읽고 판단하기, 퀴즈)이 개념을 다루고, 이 세트는 직접 만들고 권한을 시험한다. $NS 를 쓰지 않고 네임스페이스 team 을 만든다.

TEAM = "kubectl create namespace team >/dev/null 2>&1; true"
SA = lambda ns, name: f'system:serviceaccount:{ns}:{name}'
CAN = lambda verb, res, who, ns='team': f'kubectl auth can-i {verb} {res} -n {ns} --as={who}'

S_DEPLOYER = TEAM + """
kubectl -n team create serviceaccount deployer >/dev/null
kubectl -n team create role deploy-edit --verb=get,list --resource=deployments.apps >/dev/null
kubectl -n team create rolebinding deployer-rb --role=deploy-edit --serviceaccount=team:deployer >/dev/null
kubectl -n team create deployment web --image=nginx --dry-run=client -o yaml > /tmp/web.yaml
kubectl apply -f /tmp/web.yaml -n team --as=system:serviceaccount:team:deployer > /tmp/err.log 2>&1; true"""

S_WHO = TEAM + """
kubectl -n team create serviceaccount robot >/dev/null
kubectl -n team create role pod-view --verb=get,list --resource=pods >/dev/null
kubectl -n team create role secret-read --verb=get --resource=secrets >/dev/null
kubectl -n team create role cm-edit --verb=get,update --resource=configmaps >/dev/null
kubectl -n team create rolebinding rb-ops --role=pod-view --serviceaccount=team:robot >/dev/null
kubectl -n team create rolebinding rb-legacy --role=secret-read --serviceaccount=team:robot >/dev/null
kubectl -n team create rolebinding rb-config --role=cm-edit --user=alice >/dev/null
true"""

b = SetBuilder(636, 'RBAC 손연습: ServiceAccount·Role·RoleBinding 만들고 권한 시험하기, Forbidden 고치기, 클러스터 범위 권한, 남는 권한 찾기',
               '쿠버네티스는 "누가(사용자·ServiceAccount) 무엇을(리소스) 어떻게(동사) 할 수 있는지"를 RBAC 로 정합니다. 이 실습에서는 **나만 쓰는 가상 클러스터(vcluster)의 관리자**가 되어, 앱용 계정(ServiceAccount)을 만들고, 권한 묶음(Role)을 정의하고, 둘을 연결(RoleBinding)한 뒤 `kubectl auth can-i` 로 권한을 직접 시험합니다. Forbidden 오류를 고치고, 클러스터 범위 권한을 주고, 필요 없는 권한이 어디서 왔는지 찾습니다. 문제마다 새 가상 클러스터가 준비됩니다(30초~1분 걸릴 수 있어요).',
               'k8s-isolated', 'k8s', 29, 998, '🔐',
               [{"title": "RBAC 인가 사용하기", "url": "https://kubernetes.io/docs/reference/access-authn-authz/rbac/"}, {"title": "kubectl auth can-i", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_auth/kubectl_auth_can-i/"}], 6)

b.nt('앱이 쓸 계정 만들기', '사람이 아니라 프로그램(CI, 배포 도구)이 클러스터에 접속할 때는 **ServiceAccount** 를 씁니다. 네임스페이스 `team` 에 ServiceAccount `ci` 를 만드세요.',
     'ServiceAccount 를 만드는 kubectl 하위 명령이 있습니다. 네임스페이스를 지정하는 것을 잊지 마세요.',
     "kubectl -n team create serviceaccount ci\nkubectl -n team get serviceaccounts\n\n# 만들기만 해서는 아무 권한도 없다. 권한은 Role 과 RoleBinding 으로 따로 준다",
     TEAM, [chk('ServiceAccount 가 있다', 'kubectl -n team get serviceaccount ci >/dev/null 2>&1')])

b.nt('Pod 를 읽기만 하는 권한 만들기', '네임스페이스 `team` 에 Role `pod-reader` 를 만드세요. 이 Role 은 **Pod 를 조회(get)·목록(list)·지켜보기(watch)만** 할 수 있어야 합니다. (다른 동사·리소스는 넣지 않습니다)',
     'Role 을 만드는 하위 명령에 동사(--verb)와 리소스(--resource)를 줍니다. 동사는 쉼표로 여러 개 줄 수 있습니다.',
     "kubectl -n team create role pod-reader --verb=get,list,watch --resource=pods\nkubectl -n team describe role pod-reader\n\n# Role 은 한 네임스페이스 안의 권한 묶음이다. 여러 네임스페이스나 노드처럼 클러스터 범위 리소스는 ClusterRole 로 정한다",
     TEAM, [chk('Role 이 Pod 에 대한 권한이다', '[ "$(kubectl -n team get role pod-reader -o jsonpath=\'{.rules[*].resources[*]}\' 2>/dev/null)" = pods ]'),
            chk('동사가 조회 셋뿐이다', '[ "$(kubectl -n team get role pod-reader -o jsonpath=\'{.rules[*].verbs[*]}\' | tr " " "\\n" | sort | tr "\\n" " " | xargs)" = "get list watch" ]')])

b.nt('계정에 권한 연결하고 시험하기', '`team` 에 ServiceAccount `ci` 와 Role `pod-reader`(Pod 조회·목록·지켜보기)가 준비돼 있습니다. RoleBinding `ci-pod-reader` 로 둘을 연결하세요. 그다음 `kubectl auth can-i` 로 **ci 계정인 척** 시험해, Pod 목록 조회는 되고 Pod 삭제는 안 되는지 확인하세요.',
     'RoleBinding 을 만드는 하위 명령에 Role 이름과 ServiceAccount(`네임스페이스:이름`)를 줍니다. 다른 계정인 척 시험하는 옵션은 `--as` 이고, ServiceAccount 는 `system:serviceaccount:네임스페이스:이름` 형식으로 씁니다.',
     "kubectl -n team create rolebinding ci-pod-reader --role=pod-reader --serviceaccount=team:ci\nkubectl auth can-i list pods -n team --as=system:serviceaccount:team:ci\nkubectl auth can-i delete pods -n team --as=system:serviceaccount:team:ci\n\n# auth can-i 는 실제로 실행하지 않고 허용 여부만 묻는다. 권한을 준 뒤에는 늘 이렇게 시험하는 습관을 들인다",
     TEAM + "\nkubectl -n team create serviceaccount ci >/dev/null\nkubectl -n team create role pod-reader --verb=get,list,watch --resource=pods >/dev/null\ntrue",
     [chk('ci 가 Pod 목록을 볼 수 있다', CAN('list', 'pods', SA('team', 'ci')) + ' >/dev/null'),
      chk('ci 가 Pod 를 지울 수는 없다', '! ' + CAN('delete', 'pods', SA('team', 'ci')) + ' >/dev/null 2>&1'),
      chk('연결이 그 Role 과 계정을 잇는다', '[ "$(kubectl -n team get rolebinding ci-pod-reader -o jsonpath=\'{.roleRef.kind}/{.roleRef.name} {.subjects[0].kind}/{.subjects[0].namespace}/{.subjects[0].name}\' 2>/dev/null)" = "Role/pod-reader ServiceAccount/team/ci" ]')])

b.nt('Forbidden 고치기', '배포 도구용 ServiceAccount `deployer` 로 Deployment 를 만들었더니 `/tmp/err.log` 처럼 거부됐습니다. 오류를 읽고, **deployer 에 연결된 Role 에 Deployment 를 만드는 동사만 더해** deployer 가 `team` 에 Deployment 를 만들 수 있게 하세요. (새 Role·연결을 만들지 않고, 지우기·고치기 같은 다른 권한은 늘리지 않습니다)',
     '오류에 어떤 동사로 어떤 리소스(API 그룹 포함)를 하려다 막혔는지 적혀 있습니다. 그 Role 의 규칙에 빠진 동사를 더하세요. 편집·패치·다시 만들기 모두 됩니다.',
     "cat /tmp/err.log\nkubectl -n team get rolebinding deployer-rb -o jsonpath='{.roleRef.name}'; echo\nkubectl -n team create role deploy-edit --verb=get,list,create --resource=deployments.apps --dry-run=client -o yaml | kubectl apply -f -\nkubectl auth can-i create deployments.apps -n team --as=system:serviceaccount:team:deployer\nkubectl apply -f /tmp/web.yaml -n team --as=system:serviceaccount:team:deployer\n\n# 메시지의 cannot create resource \"deployments\" in API group \"apps\" 에서 빠진 것은 create 동사다. 그룹(apps)은 Role 규칙의 apiGroups 에 이미 맞게 들어 있다",
     S_DEPLOYER, [chk('deployer 가 Deployment 를 만들 수 있다', CAN('create', 'deployments.apps', SA('team', 'deployer')) + ' >/dev/null'),
                  chk('연결된 Role 에 생성 동사를 더했다', 'kubectl -n team get role deploy-edit -o jsonpath=\'{.rules[*].verbs[*]}\' | tr " " "\\n" | grep -qx create'),
                  chk('다른 권한은 늘지 않았다', '! ' + CAN('delete', 'deployments.apps', SA('team', 'deployer')) + ' >/dev/null 2>&1 && ! ' + CAN('get', 'secrets', SA('team', 'deployer')) + ' >/dev/null 2>&1 && ! ' + CAN('delete', 'pods', SA('team', 'deployer')) + ' >/dev/null 2>&1')])

b.nt('클러스터 범위 권한 주기', '모니터링 도구용 ServiceAccount `team:ci` 가 **노드 목록**을 봐야 합니다. 노드는 네임스페이스에 속하지 않는 클러스터 범위 리소스라 Role 로는 줄 수 없습니다. 노드를 조회(get)·목록(list)할 수 있는 ClusterRole `node-reader` 를 만들고, ClusterRoleBinding `ci-node-reader` 로 `team:ci` 에 연결하세요.',
     '클러스터 범위 권한은 Role·RoleBinding 의 Cluster 판을 씁니다. 만드는 방식은 3번과 같습니다.',
     "kubectl create clusterrole node-reader --verb=get,list --resource=nodes\nkubectl create clusterrolebinding ci-node-reader --clusterrole=node-reader --serviceaccount=team:ci\nkubectl auth can-i list nodes --as=system:serviceaccount:team:ci\n\n# ClusterRoleBinding 은 클러스터 전체에 권한을 준다. 범위가 넓으므로 꼭 필요한 동사·리소스만 넣는다",
     TEAM + "\nkubectl -n team create serviceaccount ci >/dev/null\ntrue",
     [chk('ci 가 노드 목록을 볼 수 있다', 'kubectl auth can-i list nodes --as=' + SA('team', 'ci') + ' >/dev/null'),
      chk('노드에 필요한 조회 권한만 있다', '[ "$(kubectl get clusterrole node-reader -o jsonpath=\'{.rules[*].verbs[*]}\' 2>/dev/null | tr " " "\\n" | sort | tr "\\n" " " | xargs)" = "get list" ]'),
      chk('연결이 그 ClusterRole 과 계정을 잇는다', '[ "$(kubectl get clusterrolebinding ci-node-reader -o jsonpath=\'{.roleRef.kind}/{.roleRef.name} {.subjects[0].kind}/{.subjects[0].namespace}/{.subjects[0].name}\' 2>/dev/null)" = "ClusterRole/node-reader ServiceAccount/team/ci" ]')])

b.nt('남는 권한이 어디서 왔나', '보안 점검에서 ServiceAccount `team:robot` 이 **Secret 을 읽을 수 있다**는 지적이 나왔습니다. robot 에는 Pod 조회 권한만 있어야 합니다. `team` 의 RoleBinding 중 **robot 에게 Secret 읽기를 주는 연결의 이름**을 `/tmp/culprit.txt` 에 저장하고, 그 연결만 지우세요. (Pod 조회 권한과 다른 계정의 연결은 그대로)',
     '먼저 robot 이 정말 Secret 을 읽을 수 있는지 시험하세요. RoleBinding 목록을 넓게 보면 각 연결의 Role 과 대상(subjects)이 보입니다.',
     "kubectl auth can-i get secrets -n team --as=system:serviceaccount:team:robot\nkubectl -n team get rolebindings -o wide\necho rb-legacy > /tmp/culprit.txt\nkubectl -n team delete rolebinding rb-legacy\nkubectl auth can-i get secrets -n team --as=system:serviceaccount:team:robot\n\n# 권한은 더하기만 된다(빼는 규칙이 없다). 남는 권한을 없애려면 그 권한을 준 연결을 찾아 지워야 한다",
     S_WHO, [chk('저장한 이름이 맞다', '[ "$(tr -d "[:space:]" < /tmp/culprit.txt)" = rb-legacy ]'),
             chk('robot 이 Secret 을 읽을 수 없다', '! ' + CAN('get', 'secrets', SA('team', 'robot')) + ' >/dev/null 2>&1'),
             chk('문제의 연결을 지웠다', '! kubectl -n team get rolebinding rb-legacy >/dev/null 2>&1'),
             chk('robot 의 Pod 조회와 다른 연결은 그대로다', CAN('list', 'pods', SA('team', 'robot')) + ' >/dev/null && kubectl -n team get rolebinding rb-ops rb-config >/dev/null 2>&1')])

b.choice('Role 과 ClusterRole', '노드 목록을 보는 권한을 줘야 합니다. 알맞은 조합은?', '5번 실습에서 노드가 어떤 범위의 리소스였는지 떠올려 보세요.',
         ['ClusterRole 과 ClusterRoleBinding', 'Role 과 RoleBinding', 'Role 과 ClusterRoleBinding', 'ServiceAccount 하나만 만들면 된다'], 0,
         '노드는 네임스페이스에 속하지 않으므로 ClusterRole 에 규칙을 두고 ClusterRoleBinding 으로 연결합니다. Role 은 한 네임스페이스 안의 리소스만 다루고, ClusterRoleBinding 은 Role 을 가리킬 수 없습니다.')

b.choice('RoleBinding 이 ClusterRole 을 가리키면', '쿠버네티스에는 대부분의 리소스를 읽기만 할 수 있는 ClusterRole `view` 가 기본으로 들어 있습니다. RoleBinding(네임스페이스 `team`)이 이 `view` 를 가리키도록 만들었습니다. 그 계정이 받는 권한의 범위는?', 'RoleBinding 이 어디에 속한 객체인지 생각해 보세요.',
         ['view 의 권한을 team 네임스페이스 안에서만 받는다', 'view 의 권한을 모든 네임스페이스에서 받는다', 'RoleBinding 은 ClusterRole 을 가리킬 수 없어 거부된다', '아무 권한도 받지 못한다'], 0,
         'RoleBinding 은 ClusterRole 을 가리킬 수 있고, 그때 권한은 그 RoleBinding 의 네임스페이스 안으로 한정됩니다. 공통 권한 묶음을 ClusterRole 로 한 번 정의해 네임스페이스마다 RoleBinding 으로 나눠 주는 흔한 방식입니다.')

b.choice('권한을 빼는 방법', '어떤 계정에 이미 준 권한 중 일부만 빼고 싶습니다. 알맞은 방법은?', '권한이 여러 연결에서 어떻게 합쳐지는지 떠올려 보세요.',
         ['그 권한을 준 Role 을 고치거나 그 연결(Binding)을 지운다', '"거부(deny)" 규칙을 담은 Role 을 하나 더 연결한다', 'ServiceAccount 를 지우면 권한만 빠지고 계정은 남는다', 'kubectl 설정 파일(kubeconfig)에서 그 권한 줄을 지운다'], 0,
         'RBAC 은 허용 규칙을 더하기만 합니다. 거부 규칙이 없으므로 권한을 줄이려면 권한을 준 Role 을 고치거나 연결을 지웁니다. 6번 실습처럼 어느 연결이 그 권한을 주는지 먼저 찾습니다.')

b.fill('다른 계정인 척 권한 묻기', 'ServiceAccount `team:ci` 가 `team` 에서 Pod 를 지울 수 있는지, 실제로 지우지 않고 물어보려 합니다. 빈칸을 채우세요.', '3번 실습에서 쓴 kubectl auth 의 하위 명령입니다.',
       'kubectl auth {0} delete pods -n team --as=system:serviceaccount:team:ci', ['can-i', 'whoami', 'reconcile', 'check'], [0],
       '`auth can-i` 는 허용 여부만 yes/no 로 답합니다. `whoami` 는 지금 내가 누구로 인증됐는지, `reconcile` 은 RBAC 객체를 파일 내용으로 맞추는 명령이고, `check` 는 없는 하위 명령입니다.')

b.order('앱에 최소 권한 주기', '새 앱이 `team` 에서 ConfigMap 만 읽게 하려 합니다. **계정 → 권한 묶음 → 연결 → 시험** 흐름으로 올바른 순서로 놓으세요.', '각 단계가 앞 단계에서 만든 것을 가리키는지 따져 보세요.',
        ['RoleBinding 으로 계정과 Role 을 연결한다', 'ServiceAccount 를 만든다', 'auth can-i 로 되는 것과 안 되는 것을 시험한다', 'ConfigMap 조회만 담은 Role 을 만든다'], [1, 3, 0, 2],
        '계정(ServiceAccount)을 만들고, 필요한 권한만 담은 Role 을 만들고, RoleBinding 으로 연결한 뒤, auth can-i 로 되는 것과 안 되는 것을 모두 시험합니다.')

if __name__ == '__main__':
    preview(b)
