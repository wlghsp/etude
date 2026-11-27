import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 792: 롤아웃 사고를 실제 상태에서 풀어 내기 — 일시 중지로 멈춘 배포, 두 리비전 사이의 차이 찾기, 내용으로 고른 리비전으로 되돌린 뒤의 번호,
#          이력이 모자라 못 돌아가는 배포, 진행 기한이 지난 배포를 앞으로 고치기, overlay 가 조용히 무시되는 kustomize, 해시 ConfigMap 정리.
# 비교한 세트(k8s 터미널 전체 + 같은 단원 형제): 6/230/20(rollout 기본·undo·--to-revision·history), 26/496(pause 사용법·revisionHistoryLimit 설정·change-cause),
#   33/345(틀린 이미지 롤백, progressDeadlineSeconds 20초 낮추기, history --revision 으로 이미지 읽기, 막힌 중 가용 수), 482/647/667/703/730(kustomize 변환기·diff -k·해시가 롤링 일으킴·replacements·component),
#   683(Recreate·퍼센트), 783(정상 종료·maxUnavailable·preStop), 763/740(다른 주제), 666(새 리비전을 만드는 변경), 672(ReplicaSet 생성 순서 읽기), 496:9(Pod 를 거느린 ReplicaSet 찾기).
# 새로운 점(모두 학습자가 상태를 읽고 판단해야 하는 사고 풀이):
#   1) 누군가 pause 해 둔 Deployment: 두 변경이 "성공"했는데 Pod 가 그대로인 이유를 Progressing 조건(DeploymentPaused)에서 읽고, 한 번의 롤아웃으로 반영.
#   2) 리비전 2 와 3 의 Pod 템플릿을 비교해 바뀐 환경 변수를 찾기 (앞 리비전의 diff 는 미끼). 345/500 은 이미지 한 줄을 읽는 것뿐.
#   3) 번호가 아니라 내용(INDEX_MODE)으로 되돌릴 리비전을 고르고, 되돌린 뒤 현재 리비전 번호가 새로 매겨진다는 것을 확인.
#   4) revisionHistoryLimit 이 낮아 --to-revision 이 실패하는 사고(26/496 은 값을 정하는 것까지만): 정상 버전을 직접 지정해 복구하고 한도를 고침.
#   5) ProgressDeadlineExceeded 를 조건 message 로 읽고(어느 ReplicaSet 이 기한을 넘겼나), 롤백 없이 앞으로 고쳐 Progressing 이 NewReplicaSetAvailable 로 돌아오게 함. (345 는 기한을 줄이는 쪽)
#   6) kustomize 5.8 에서 조용히 무시되는 두 가지: images 의 name 이 이미지 이름이 아님, patches target 이 접두사 붙은 이름 — 빌드 결과와 기대를 대조해 찾고 다시 적용.
#   7) configMapGenerator 가 쌓아 둔 해시 ConfigMap 정리: 옛 ReplicaSet 이 아직 참조하는 것은 남겨야 undo 가 산다.
# 학습자 셸의 기본 네임스페이스는 $NS. 이미지는 nginx:1.24~1.27 (quest-images.txt 에 있음), 받기는 setup 에서만 기다린다(이미 받아 둔 이미지).

K = 'kubectl -n "$NS"'
REV = r"{.metadata.annotations.deployment\.kubernetes\.io/revision}"
CLEAN = ('rm -rf /tmp/lab /tmp/*.txt /tmp/.e2 /tmp/.e3; ' + K + ' delete deployment portal invoice search ledger checkout prod-web board --ignore-not-found --wait=false >/dev/null 2>&1; '
         'for x in $(' + K + ' get configmap -o name 2>/dev/null | grep "/app-config-"); do ' + K + ' delete "$x" --ignore-not-found --wait=false >/dev/null 2>&1; done; '
         'mkdir -p /tmp/lab')


def md5(text): return hashlib.md5(text.encode()).hexdigest()


def poll(cond, n=8):
    return 'i=0; until ' + cond + '; do i=$((i+1)); [ "$i" -gt ' + str(n) + ' ] && break; sleep 1; done; ' + cond


def drev(name): return K + ' get deploy ' + name + " -o jsonpath='" + REV + "'"


def ready_cond(name, n):
    return '[ "$(' + K + ' get deploy ' + name + " -o jsonpath='{.status.updatedReplicas}/{.status.availableReplicas}/{.status.replicas}/{.spec.replicas}')\" = \"%d/%d/%d/%d\" ]" % (n, n, n, n)


# ---------- 1. 누군가 멈춰 둔 Deployment ----------
S1 = (CLEAN + '\n' + K + ' create deployment portal --image=nginx:1.25 --replicas=2 >/dev/null && ' + K + ' rollout status deploy/portal --timeout=120s >/dev/null && '
      + K + ' rollout pause deploy/portal >/dev/null && ' + K + ' set image deploy/portal nginx=nginx:1.26 >/dev/null && ' + K + ' set env deploy/portal FEATURE_X=on >/dev/null\n'
      'i=0; until [ "$(' + K + ' get deploy portal -o jsonpath=\'{.status.conditions[?(@.type=="Progressing")].reason}\')" = DeploymentPaused ]; do i=$((i+1)); [ "$i" -gt 30 ] && break; sleep 1; done')

# ---------- 2. 두 리비전 사이의 차이 ----------
MK2 = ('mk(){ cat > /tmp/lab/invoice.yaml <<EOF\n'
       'apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: invoice\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: invoice\n  template:\n    metadata:\n      labels:\n        app: invoice\n'
       '    spec:\n      containers:\n      - name: app\n        image: nginx:$1\n        env:\n        - name: POOL_SIZE\n          value: "$2"\n        - name: CONN_TIMEOUT\n          value: "$3"\n        - name: BATCH_LIMIT\n          value: "$4"\nEOF\n'
       + K + ' apply -f /tmp/lab/invoice.yaml >/dev/null && ' + K + ' rollout status deploy/invoice --timeout=120s >/dev/null; }')
S2 = (CLEAN + '\n' + MK2 + '\n'
      'mk 1.25 37 21 210; mk 1.26 46 21 210; mk 1.26 46 34 210\n'
      'rm -f /tmp/lab/invoice.yaml')

# ---------- 3. 내용으로 고른 리비전으로 되돌리기 ----------
MK3 = ('mk(){ cat > /tmp/lab/search.yaml <<EOF\n'
       'apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: search\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: search\n  template:\n    metadata:\n      labels:\n        app: search\n'
       '    spec:\n      containers:\n      - name: app\n        image: nginx:$1\n        env:\n        - name: INDEX_MODE\n          value: $2\nEOF\n'
       + K + ' apply -f /tmp/lab/search.yaml >/dev/null && ' + K + ' rollout status deploy/search --timeout=120s >/dev/null; }')
S3 = CLEAN + '\n' + MK3 + '\nmk 1.24 full; mk 1.25 full; mk 1.25 compact; mk 1.26 compact; rm -f /tmp/lab/search.yaml'

# ---------- 4. 이력이 모자라 못 돌아가는 배포 ----------
MK4 = ('mk(){ cat > /tmp/lab/ledger.yaml <<EOF\n'
       'apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: ledger\nspec:\n  replicas: 2\n  revisionHistoryLimit: 1\n  selector:\n    matchLabels:\n      app: ledger\n  template:\n    metadata:\n      labels:\n        app: ledger\n'
       '    spec:\n      containers:\n      - name: app\n        image: nginx:$1\nEOF\n'
       + K + ' apply -f /tmp/lab/ledger.yaml >/dev/null && ' + K + ' rollout status deploy/ledger --timeout=120s >/dev/null; }')
S4 = (CLEAN + '\n' + MK4 + '\nmk 1.24; mk 1.25; mk 1.26; rm -f /tmp/lab/ledger.yaml\n'
      'i=0; until [ "$(' + K + ' get rs -l app=ledger -o name | wc -l)" -eq 2 ]; do i=$((i+1)); [ "$i" -gt 30 ] && break; sleep 1; done')

# ---------- 5. 진행 기한이 지난 배포 ----------
MK5 = ('mk(){ cat > /tmp/lab/checkout.yaml <<EOF\n'
       'apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: checkout\nspec:\n  replicas: 2\n  progressDeadlineSeconds: 10\n  strategy:\n    rollingUpdate:\n      maxSurge: 1\n      maxUnavailable: 0\n'
       '  selector:\n    matchLabels:\n      app: checkout\n  template:\n    metadata:\n      labels:\n        app: checkout\n      annotations:\n        etude.example.com/run: "$RUN"\n    spec:\n      containers:\n      - name: web\n        image: nginx:$1\n'
       '        readinessProbe:\n          httpGet:\n            path: $2\n            port: 80\n          periodSeconds: 2\nEOF\n'
       + K + ' apply -f /tmp/lab/checkout.yaml >/dev/null; }')
S5 = (CLEAN + '\n' + MK5 + '\nRUN=$(date +%s%N)\nmk 1.25 / && ' + K + ' rollout status deploy/checkout --timeout=120s >/dev/null && mk 1.26 /ready; rm -f /tmp/lab/checkout.yaml\n'
      'i=0; until [ "$(' + K + ' get deploy checkout -o jsonpath=\'{.status.conditions[?(@.type=="Progressing")].reason}\')" = ProgressDeadlineExceeded ]; do i=$((i+1)); [ "$i" -gt 60 ] && break; sleep 1; done')

# ---------- 6. kustomize overlay 가 조용히 무시되는 경우 ----------
BASE_DEP = ('apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: web\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: web\n  template:\n    metadata:\n      labels:\n        app: web\n'
            '    spec:\n      containers:\n      - name: web\n        image: docker.io/library/nginx:1.25\n')
BASE_K = 'resources:\n- deployment.yaml\n'
PROD_K = ('resources:\n- ../../base\nnamePrefix: prod-\nimages:\n- name: web\n  newTag: "1.27"\npatches:\n- target:\n    kind: Deployment\n    name: prod-web\n  patch: |-\n'
          '    - op: replace\n      path: /spec/replicas\n      value: 4\n')
B6 = '/tmp/lab/shop/overlays/prod'
S6 = (CLEAN + '\nmkdir -p /tmp/lab/shop/base ' + B6 + '\ncat > /tmp/lab/shop/base/deployment.yaml <<\'EOF\'\n' + BASE_DEP + 'EOF\n'
      "cat > /tmp/lab/shop/base/kustomization.yaml <<'EOF'\n" + BASE_K + "EOF\ncat > " + B6 + "/kustomization.yaml <<'EOF'\n" + PROD_K + 'EOF\n'
      + K + ' apply -k ' + B6 + ' >/dev/null')

# ---------- 7. 쌓이는 해시 ConfigMap ----------
DEP7 = ('apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: board\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: board\n  template:\n    metadata:\n      labels:\n        app: board\n'
        '    spec:\n      containers:\n      - name: app\n        image: nginx:1.27\n        envFrom:\n        - configMapRef:\n            name: app-config\n')
S7 = (CLEAN + '\nmkdir -p /tmp/lab/board\ncat > /tmp/lab/board/deployment.yaml <<\'EOF\'\n' + DEP7 + 'EOF\n'
      'for v in info debug warn error; do\n'
      'printf "%s\\n" "resources:" "- deployment.yaml" "configMapGenerator:" "- name: app-config" "  literals:" "  - LOG_LEVEL=$v" > /tmp/lab/board/kustomization.yaml\n'
      + K + ' apply -k /tmp/lab/board >/dev/null && ' + K + ' rollout status deploy/board --timeout=120s >/dev/null\ndone')

b = SetBuilder(792, '롤아웃 사고 풀이: 멈춘 배포, 리비전 사이의 차이, 모자란 이력, 진행 기한이 지난 배포, 조용히 무시되는 overlay, 쌓이는 ConfigMap',
               '배포 명령은 성공했는데 일이 풀리지 않을 때, 운영자는 클러스터가 실제로 가진 상태를 읽어 원인을 찾습니다. 일시 중지가 걸려 Pod 가 그대로인 Deployment, 두 리비전의 Pod 템플릿을 견줘 바뀐 설정 찾기, 내용으로 고른 리비전으로 되돌린 뒤의 리비전 번호, '
               '이력 보관 개수가 모자라 돌아갈 수 없는 배포, 진행 기한이 지난 롤아웃을 롤백 없이 고치기, 오류 없이 무시되는 kustomize overlay, 이름에 해시가 붙어 쌓인 ConfigMap 정리를 직접 풀어 봅니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 63, 90, '🛠️',
               [{"title": "Deployment 의 롤아웃", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#updating-a-deployment"},
                {"title": "Deployment 의 상태와 진행 기한", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#deployment-status"},
                {"title": "Kustomize 로 설정 관리", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/"},
                {"title": "kubectl rollout", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout/"}], 792)

# 1
b.nt('이미지를 올렸는데 Pod 가 그대로인 Deployment',
     'Deployment `portal`(Pod 2개)의 이미지를 `nginx:1.26` 으로 올리고 환경 변수 `FEATURE_X=on` 도 넣었다고 합니다. 두 명령 모두 성공했는데 새 Pod 는 뜨지 않고 옛 Pod 가 그대로입니다.\n\n'
     '1. Deployment 의 `Progressing` 조건에 적힌 **reason** 한 단어를 `/tmp/reason.txt` 에 저장하세요. (멈춰 있는 지금 상태에서 읽으세요)\n'
     '2. 두 변경이 모두 반영되게 하세요. 롤아웃은 **한 번**만 일어나야 하고(리비전 2), Deployment 를 지우고 다시 만들면 안 됩니다. 새 Pod 가 모두 준비될 때까지 기다린 뒤 끝내세요.',
     '`status.conditions` 에서 `Progressing` 을 찾아 보고, spec 에 평소엔 보이지 않던 필드가 있는지 살펴보세요. 롤아웃을 다루는 `kubectl rollout` 의 하위 명령을 `--help` 로 훑어보는 것도 방법입니다.',
     "kubectl get deploy portal -n $NS -o jsonpath='{.spec.paused}'; echo\nkubectl get deploy portal -n $NS -o jsonpath='{.status.conditions[?(@.type==\"Progressing\")].reason}' > /tmp/reason.txt\ncat /tmp/reason.txt\n"
     "kubectl rollout resume deploy/portal -n $NS\nkubectl rollout status deploy/portal -n $NS --timeout=120s\n\n"
     "# DeploymentPaused. 일시 중지 중에는 spec 만 바뀌고 롤아웃은 시작되지 않는다. 풀면 쌓인 변경이 한 번의 롤아웃(리비전 2)으로 나간다",
     S1, [chk('멈춘 이유를 저장했다', '[ "$(tr -d \' \\r\\n\' < /tmp/reason.txt 2>/dev/null)" = DeploymentPaused ]'),
          chk('롤아웃을 막던 설정이 풀려 있다', '[ "$(' + K + ' get deploy portal -o jsonpath=\'{.spec.paused}\')" != true ]'),
          chk('이미지와 환경 변수 변경이 모두 Pod 템플릿에 들어 있다',
              'v=$(' + K + ' get deploy portal -o jsonpath=\'{.spec.template.spec.containers[0].image}{" "}{range .spec.template.spec.containers[0].env[*]}{.name}={.value}{" "}{end}\'); '
              'echo "$v" | grep -q "^nginx:1.26 " && echo "$v" | grep -q "FEATURE_X=on"'),
          chk('롤아웃은 한 번만 일어났고 처음 리비전이 이력에 남아 있다',
              '[ "$(' + drev('portal') + ')" = 2 ] && [ "$(' + K + ' get rs -l app=portal -o jsonpath=\'{range .items[*]}' + REV + '{" "}{.spec.template.spec.containers[0].image}{"\\n"}{end}\' | grep -c "^1 nginx:1.25$")" = 1 ]'),
          chk('새 Pod 가 모두 준비됐다', poll(ready_cond('portal', 2)))])
# 2
b.nt('두 리비전 사이에서 바뀐 환경 변수 찾기',
     'Deployment `invoice`(Pod 1개)는 세 번 배포됐고, 리비전 3 을 올린 뒤부터 느려졌다고 합니다. 리비전 2 는 정상이었습니다.\n\n'
     '**리비전 2 와 리비전 3 사이에서 값이 바뀐 환경 변수**를 찾아, `이름=리비전 2 의 값` 꼴로 한 줄을 `/tmp/changed.txt` 에 저장하세요. (예: `NAME=10`)\n\nDeployment 는 그대로 두세요.',
     '`kubectl rollout history` 에 리비전 번호를 지정하면 그 시점의 Pod 템플릿이 나옵니다. 두 리비전을 각각 읽어 견줘 보세요. 처음 두 리비전 사이에서 바뀐 것은 이번 질문의 답이 아닙니다.',
     "kubectl rollout history deploy/invoice -n $NS --revision=2 > /tmp/r2.txt\nkubectl rollout history deploy/invoice -n $NS --revision=3 > /tmp/r3.txt\ndiff /tmp/r2.txt /tmp/r3.txt\n"
     "grep -vxFf /tmp/r3.txt /tmp/r2.txt | grep '_\\|LIMIT' | tr -d ' \\t' | sed 's/:/=/' > /tmp/changed.txt\ncat /tmp/changed.txt\n\n"
     "# 위 diff 에서 환경 변수 줄(리비전 2 쪽)의 값을 NAME=값 으로 적으면 된다",
     S2, [chk('결과를 저장했다', '[ -s /tmp/changed.txt ]'),
          chk('Deployment 는 그대로다(리비전 3 이 현재)', '[ "$(' + drev('invoice') + ')" = 3 ]'),
          chk('리비전 2 와 3 사이에서 바뀐 변수와 리비전 2 의 값이다', '[ "$(tr -d \' \\r\' < /tmp/changed.txt | sed \'/^$/d\')" = CONN_TIMEOUT=21 ]')])
# 3
b.nt('검색 결과가 이상해진 Deployment 를 정상 시점으로 되돌리기',
     'Deployment `search`(Pod 2개)는 네 번 배포됐습니다. 환경 변수 `INDEX_MODE` 가 `compact` 로 바뀐 배포부터 검색 결과가 이상합니다. **`INDEX_MODE=full` 이던 배포 중 가장 최근 것**으로 되돌리세요.\n\n'
     '되돌린 뒤 Deployment 의 **현재 리비전 번호**를 `/tmp/rev.txt` 에 번호만 저장하세요. 새 Pod 가 모두 준비될 때까지 기다린 뒤 끝내세요. Deployment 를 지우고 다시 만들면 안 됩니다.',
     '리비전마다 Pod 템플릿을 읽어서 어느 시점에 값이 바뀌었는지 찾으세요. 현재 리비전 번호는 Deployment 의 어노테이션이나 `rollout history` 의 마지막 줄에 있습니다.',
     "for r in 1 2 3 4; do echo \"== $r\"; kubectl rollout history deploy/search -n $NS --revision=$r | grep -E 'INDEX_MODE|Image'; done\n"
     "kubectl rollout undo deploy/search -n $NS --to-revision=2\nkubectl rollout status deploy/search -n $NS --timeout=120s\n"
     "kubectl get deploy search -n $NS -o jsonpath='{.metadata.annotations.deployment\\.kubernetes\\.io/revision}' > /tmp/rev.txt\ncat /tmp/rev.txt\n\n"
     "# 되돌리기는 리비전 2 를 새 번호(5)로 다시 올린다. 번호는 계속 늘기만 하므로 되돌린 뒤에도 '2' 가 되지 않는다",
     S3, [chk('Pod 템플릿이 INDEX_MODE=full 이고 이미지는 그 시점의 것이다',
              'v=$(' + K + ' get deploy search -o jsonpath=\'{.spec.template.spec.containers[0].image}{" "}{range .spec.template.spec.containers[0].env[*]}{.name}={.value}{" "}{end}\'); [ "$v" = "nginx:1.25 INDEX_MODE=full " ]'),
          chk('저장한 번호가 지금 리비전과 같다', 'r=$(' + drev('search') + '); [ -n "$r" ] && [ "$(tr -dc 0-9 < /tmp/rev.txt 2>/dev/null)" = "$r" ] && [ "$r" -ge 5 ]'),
          chk('이력이 그대로 남아 있다(지우고 다시 만들지 않았다)', '[ "$(' + K + ' get rs -l app=search -o name | wc -l)" -ge 4 ]'),
          chk('새 Pod 가 모두 준비됐다', poll(ready_cond('search', 2)))])
# 4
b.nt('옛 버전으로 되돌리려는데 이력에 없다',
     'Deployment `ledger`(Pod 2개)는 세 번 배포됐고 지금(`nginx:1.26`)부터 오류가 납니다. 마지막으로 정상이던 버전은 `nginx:1.24` 입니다. 서비스를 이 버전으로 되돌리세요. 되돌리기 명령이 어떻게 되는지 직접 해 보고, 안 되면 이유를 찾으세요.\n\n'
     '같은 일이 또 생겨도 **최근 이전 버전 3개**로는 돌아갈 수 있도록 이력 설정도 고치세요. Deployment 를 지우고 다시 만들면 안 됩니다. 새 Pod 가 모두 준비될 때까지 기다린 뒤 끝내세요.',
     '`rollout history` 에 어떤 리비전이 남아 있는지 보고, 클러스터의 ReplicaSet 목록과도 견줘 보세요. 이력이 몇 개까지 남을지는 Deployment 의 spec 에서 정합니다.',
     "kubectl rollout history deploy/ledger -n $NS\nkubectl rollout undo deploy/ledger -n $NS --to-revision=1   # error: unable to find specified revision 1 in history\n"
     "kubectl patch deploy ledger -n $NS -p '{\"spec\":{\"revisionHistoryLimit\":4}}'\nkubectl set image deploy/ledger -n $NS app=nginx:1.24\nkubectl rollout status deploy/ledger -n $NS --timeout=120s\n\n"
     "# 보관 개수가 1 이라 리비전 1 의 ReplicaSet 은 이미 지워졌다. 되돌릴 이력이 없으니 정상 이미지를 직접 지정하고, 한도를 올려 다음 사고에 대비한다",
     S4, [chk('서비스가 정상 버전 이미지로 돌아갔다', '[ "$(' + K + ' get deploy ledger -o jsonpath=\'{.spec.template.spec.containers[0].image}\')" = nginx:1.24 ]'),
          chk('이전 버전 3개를 남기도록 이력 설정이 되어 있다', 'l=$(' + K + ' get deploy ledger -o jsonpath=\'{.spec.revisionHistoryLimit}\'); [ -n "$l" ] && [ "$l" -ge 3 ]'),
          chk('Deployment 는 지우고 다시 만들지 않았다', 'r=$(' + drev('ledger') + '); [ -n "$r" ] && [ "$r" -ge 4 ]'),
          chk('새 Pod 가 모두 준비됐다', poll(ready_cond('ledger', 2)))])
# 5
b.nt('배포가 멈춘 지 한참인데 옛 Pod 가 계속 서비스한다',
     'Deployment `checkout`(Pod 2개)을 `nginx:1.26` 으로 올렸는데 배포가 끝나지 않고 멈춰 있습니다. 새 Pod 는 `Running` 인데 `Ready` 가 되지 않고, 롤아웃은 진행 기한을 이미 넘겼습니다.\n\n'
     '1. 기한을 넘겼다고 알리는 **ReplicaSet 이름**을 Deployment 의 상태(조건)에서 찾아 `/tmp/stuck-rs.txt` 에 저장하세요.\n'
     '2. **롤백하지 말고** `nginx:1.26` 을 유지한 채 원인을 고쳐 배포가 끝나게 하세요. 끝나면 `Progressing` 조건이 성공 상태로 돌아와야 하고, 준비 점검(readiness)은 남겨 두세요. 새 Pod 가 모두 준비될 때까지 기다린 뒤 끝내세요.',
     'Deployment 의 `status.conditions` 에서 Progressing 의 message 를 읽으세요. 준비가 안 되는 Pod 는 `describe` 로 이벤트를 보면 이유가 나옵니다.',
     "kubectl get deploy checkout -n $NS -o jsonpath='{.status.conditions[?(@.type==\"Progressing\")].message}'; echo\n"
     "kubectl get deploy checkout -n $NS -o jsonpath='{.status.conditions[?(@.type==\"Progressing\")].message}' | grep -o 'checkout-[a-z0-9]*' > /tmp/stuck-rs.txt\n"
     "kubectl describe pod -n $NS -l app=checkout | grep -i 'readiness'\n"
     "kubectl patch deploy checkout -n $NS --type json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/readinessProbe/httpGet/path\",\"value\":\"/\"}]'\n"
     "kubectl rollout status deploy/checkout -n $NS --timeout=120s\n\n"
     "# 기한이 지나도 컨트롤러는 포기하지 않는다(조건에 표시만 한다). 원인을 고치면 새 ReplicaSet 이 끝까지 올라가 Progressing 이 NewReplicaSetAvailable 로 돌아온다",
     S5, [chk('기한을 넘긴 ReplicaSet 이름을 저장했다',
              'n=$(grep -o "checkout-[a-z0-9]*" /tmp/stuck-rs.txt 2>/dev/null | head -1); [ -n "$n" ] && [ "$(' + K + ' get rs "$n" -o jsonpath=\'' + REV + '\' 2>/dev/null)" = 2 ]'),
          chk('롤백하지 않고 1.26 으로 배포가 끝났다(Progressing 이 성공 상태)',
              poll('[ "$(' + K + ' get deploy checkout -o jsonpath=\'{.status.conditions[?(@.type=="Progressing")].reason}{" "}{.spec.template.spec.containers[0].image}\')" = "NewReplicaSetAvailable nginx:1.26" ]', 5)),
          chk('준비 점검은 그대로 있다', '[ -n "$(' + K + ' get deploy checkout -o jsonpath=\'{.spec.template.spec.containers[0].readinessProbe}\')" ]'),
          chk('새 Pod 가 모두 준비됐다', poll(ready_cond('checkout', 2), 5))])
# 6
b.nt('운영 overlay 를 적용했는데 복제본 수와 이미지가 그대로다',
     '`/tmp/lab/shop/base` 는 개발용으로 그대로 쓰는 base(Deployment `web`)이고, `/tmp/lab/shop/overlays/prod` 는 운영용 overlay 입니다. 이 overlay 를 `kubectl apply -k` 해서 운영 Deployment `prod-web` 이 떠 있는데, '
     '**복제본이 2개에 `nginx:1.25`** 이고 오류 메시지는 하나도 없었습니다.\n\n운영에서 원하는 값은 **복제본 4개, 이미지 태그 `1.27`**(이름 앞 `prod-` 는 그대로)입니다. base 는 고치지 말고 overlay 만 고쳐서, 만든 결과를 확인한 다음 다시 적용하세요.',
     '적용하기 전에 `kubectl kustomize` 로 결과를 보면 원하는 값과 다른 곳이 바로 보입니다. 각 변환 항목이 **무엇을 찾아서** 바꾸는지(이름을 무엇과 맞추는지) 생각해 보세요.',
     "kubectl kustomize /tmp/lab/shop/overlays/prod | grep -E 'name:|replicas|image:'\n"
     "cat > /tmp/lab/shop/overlays/prod/kustomization.yaml <<'EOF'\nresources:\n- ../../base\nnamePrefix: prod-\nimages:\n- name: docker.io/library/nginx\n  newTag: \"1.27\"\n"
     "patches:\n- target:\n    kind: Deployment\n    name: web\n  patch: |-\n    - op: replace\n      path: /spec/replicas\n      value: 4\nEOF\n"
     "kubectl kustomize /tmp/lab/shop/overlays/prod | grep -E 'name:|replicas|image:'\nkubectl apply -k /tmp/lab/shop/overlays/prod -n $NS\n\n"
     "# images 의 name 은 컨테이너 이름이 아니라 이미지 이름(태그 앞부분, base 에 적힌 그대로)이고, patches 의 target 은 접두사가 붙기 전 이름(web)으로 고른다. 맞는 대상이 없어도 오류 없이 지나가므로 빌드 결과를 꼭 본다",
     S6, [chk('base 는 고치지 않았다', '[ "$(md5sum /tmp/lab/shop/base/deployment.yaml | awk \'{print $1}\')" = ' + md5(BASE_DEP) + ' ] && [ "$(md5sum /tmp/lab/shop/base/kustomization.yaml | awk \'{print $1}\')" = ' + md5(BASE_K) + ' ]'),
          chk('overlay 는 여전히 base 를 가져다 쓴다',
              r"""it=$(grep -v '^[[:space:]]*#' """ + B6 + r"""/kustomization.yaml | sed 's/[[:space:]]#.*$//' | awk '/^resources:/{f=1; s=$0; sub(/^resources:[ ]*/,"",s); if(s!="")print s; next} /^[a-zA-Z]/{f=0} f' | sed 's/^[[:space:]]*-[[:space:]]*//' | tr -d '[]", ' | sed '/^$/d'); [ "$it" = ../../base ] || [ "$it" = ../../base/ ]"""),
          chk('빌드 결과에 prod-web 하나가 복제본 4개로 나온다',
              'o=$(kubectl kustomize ' + B6 + ' 2>/dev/null); [ "$(echo "$o" | grep -c "^kind: Deployment$")" = 1 ] && echo "$o" | grep -q "^  name: prod-web$" && echo "$o" | grep -q "^  replicas: 4$"'),
          chk('빌드 결과의 이미지 태그가 1.27 이다', 'kubectl kustomize ' + B6 + ' 2>/dev/null | grep -Eq "image: (docker[.]io/library/)?nginx:1[.]27$"'),
          chk('클러스터의 prod-web 이 그 값으로 적용됐다',
              'v=$(' + K + ' get deploy prod-web -o jsonpath=\'{.spec.replicas}{" "}{.spec.template.spec.containers[0].image}\' 2>/dev/null); echo "$v" | grep -Eq "^4 (docker[.]io/library/)?nginx:1[.]27$"')])
# 7
b.nt('이름 끝에 해시가 붙은 ConfigMap 이 계속 쌓인다',
     'Deployment `board` 는 kustomize 의 configMapGenerator 로 만든 ConfigMap `app-config-해시` 를 환경 변수로 받습니다. 설정을 네 번 바꿔 적용하다 보니 `app-config-…` ConfigMap 이 네 개 쌓였습니다.\n\n'
     '정리 규칙: **지금 쓰는 설정과 바로 직전 설정만** 남기고 나머지 `app-config-…` ConfigMap 은 지웁니다. 직전 설정으로 `rollout undo` 가 계속 되어야 하고, 앞으로도 Deployment 가 이전 버전을 **하나만** 보관하도록 하세요. '
     'Deployment 를 지우고 다시 만들거나 새로 롤아웃하지 마세요. 새 Pod 가 모두 준비된 상태로 끝내세요.',
     '어느 ConfigMap 을 아직 쓰는지는 이름이 아니라 Deployment 와 ReplicaSet 의 Pod 템플릿이 말해 줍니다. 옛 ReplicaSet 이 몇 개 남는지는 Deployment 의 spec 으로 정합니다.',
     "kubectl patch deploy board -n $NS -p '{\"spec\":{\"revisionHistoryLimit\":1}}'\nsleep 3\nkubectl get rs -n $NS -l app=board\n"
     "kubectl get rs -n $NS -l app=board -o jsonpath='{range .items[*]}{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}{\"\\n\"}{end}' | sort -u > /tmp/keep.txt\n"
     "for c in $(kubectl get cm -n $NS -o name | sed 's#.*/##' | grep '^app-config-'); do grep -qx \"$c\" /tmp/keep.txt || kubectl delete cm \"$c\" -n $NS; done\nkubectl get cm -n $NS\nrm -f /tmp/keep.txt\n\n"
     "# 한도를 1 로 낮추면 오래된 ReplicaSet 두 개가 지워져 그 ReplicaSet 들이 쓰던 ConfigMap 만 아무도 쓰지 않게 된다. ReplicaSet 이 아직 참조하는 것을 지우면 undo 한 Pod 가 CreateContainerConfigError 가 된다",
     S7, [chk('Deployment 는 이전 버전을 하나만 보관한다', '[ "$(' + K + ' get deploy board -o jsonpath=\'{.spec.revisionHistoryLimit}\')" = 1 ]'),
          chk('롤아웃은 새로 하지 않았다', '[ "$(' + drev('board') + ')" = 4 ]'),
          chk('남은 ReplicaSet 은 지금 것과 직전 것 둘이다', poll('[ "$(' + K + ' get rs -l app=board -o name | wc -l)" -eq 2 ]')),
          chk('남은 ConfigMap 은 지금 것과 직전 것 둘뿐이고 ReplicaSet 이 그것을 쓴다',
              'want="app-config-68d5cgcdf4\napp-config-dfk4bdbtkk"; '
              'refs=$(' + K + ' get rs -l app=board -o jsonpath=\'{range .items[*]}{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}{"\\n"}{end}\' | sort -u); '
              'have=$(' + K + ' get configmap -o name | sed "s#.*/##" | grep "^app-config-" | sort); [ "$refs" = "$want" ] && [ "$have" = "$want" ]'),
          chk('새 Pod 가 모두 준비됐다', poll(ready_cond('board', 1)))])
# 8
b.choice('revisionHistoryLimit 를 0 으로 두면', 'Deployment 의 `spec.revisionHistoryLimit` 를 `0` 으로 두면 어떻게 될까요?', '롤아웃 때 옛 ReplicaSet 이 어떻게 되는지, 그 ReplicaSet 이 어디에 쓰였는지 생각해 보세요.',
         ['롤링 업데이트는 되지만 옛 ReplicaSet 이 안 남는다', '롤링 업데이트가 꺼져 모든 Pod 가 한꺼번에 교체되어 버린다', '업데이트할 때마다 Deployment 가 통째로 새로 만들어진다', '진행 기한이 0 초가 되어 롤아웃이 곧바로 실패로 표시된다'], 0,
         '옛 ReplicaSet 이 곧바로 정리되어 새 버전만 남습니다. 롤링 업데이트(점진 교체)는 정상이지만 `rollout undo` 가 쓸 리비전이 없어 되돌릴 수 없습니다. 교체 방식은 `strategy` 가, 진행 기한은 `progressDeadlineSeconds` 가 정하며 이 값과 무관합니다.')
# 9
b.fill('서비스할 수 있는 상태가 될 때까지 기다리기', '`web` Deployment 의 조건 중 **최소 복제본 수가 충족됐음을 알리는 조건**이 `True` 가 될 때까지 최대 60초 기다리는 명령을 완성하세요.', '`kubectl get deploy -o yaml` 의 `status.conditions` 에 조건 종류(`type`)와 reason 이 함께 나옵니다.',
       'kubectl wait --for=condition={0}=True deployment/web --timeout=60s', ['Available', 'AvailableReplicas', 'Progressing', 'Complete', 'Ready'], [0],
       '`Available` 조건은 최소 개수의 Pod 가 가용할 때 True 이고 reason 이 `MinimumReplicasAvailable` 입니다. `Progressing` 은 롤아웃 진행 여부(`NewReplicaSetAvailable`, `ProgressDeadlineExceeded` …), `ReplicaFailure` 는 Pod 를 만들지 못할 때 붙습니다. `Complete`·`Ready` 는 Deployment 에 없는 조건이라 기다려도 끝나지 않습니다.')
# 10
b.order('멈춘 Deployment 를 이전 정상 버전으로 되돌리는 순서', 'Deployment `web` 에 새 버전을 올렸는데 Pod 가 그대로입니다. 이유를 아직 모르고, 돌아갈 정상 리비전 번호는 알고 있습니다. 일시 중지 상태에서는 되돌리기 명령이 거부됩니다. 처음 확인부터 마지막 확인까지 순서대로 놓으세요.', '무엇을 하기 전에 무엇이 끝나 있어야 하는지만 생각하세요.',
         ['되돌린 롤아웃이 끝났는지 `rollout status` 로 본다', '`rollout undo --to-revision` 으로 정상 리비전으로 되돌린다', 'Progressing 조건의 reason 을 읽어 멈춘 이유를 확인한다', '`rollout resume` 으로 일시 중지를 푼다'], [2, 3, 1, 0],
         '먼저 조건의 reason(`DeploymentPaused`)으로 멈춘 이유를 확인합니다. 일시 중지 상태에서는 `undo` 가 "you cannot rollback a paused deployment" 로 거부되므로 `resume` 으로 풀고, 그다음 정상 리비전으로 되돌린 뒤 `rollout status` 로 끝까지 확인합니다.')

if __name__ == '__main__':
    preview(b)
