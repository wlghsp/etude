import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 647: Kustomize 응용 손연습 — JSON 패치, secretGenerator, 설정 바꾸면 롤링되는 원리, diff -k, namespace·commonAnnotations, 깨진 kustomization 고치기, images 로 롤아웃.
# 앞 세트: 482(kustomize 기본: namePrefix·images·replicas·labels·configMapGenerator·patches·apply/delete -k), 202/307(퀴즈). 여기서는 겹치지 않는 변환기와 운영 흐름을 다룬다.
# 학습자 셸의 기본 네임스페이스는 세션 네임스페이스($NS). 이미지 받기는 기다리지 않는다(체크는 스펙과 리비전만 본다).

CLEAN = ("rm -rf /tmp/app /tmp/*.txt /tmp/*.yaml /tmp/.orig-cm; "
         'kubectl delete deployment web -n "$NS" --ignore-not-found --wait=false >/dev/null 2>&1; '
         'for x in $(kubectl get configmap,secret -n "$NS" -o name 2>/dev/null | grep "/web-\\|/db-auth"); do kubectl delete "$x" -n "$NS" --ignore-not-found --wait=false >/dev/null 2>&1; done; '
         "mkdir -p /tmp/app")

DEP = """cat > /tmp/app/deployment.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 1
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
      - name: web
        image: nginx
EOF"""

DEP_CM = """cat > /tmp/app/deployment.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 1
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
      - name: web
        image: nginx
        envFrom:
        - configMapRef:
            name: web-config
EOF"""

def kfile(body):
    return "cat > /tmp/app/kustomization.yaml <<'EOF'\n" + body + "\nEOF"

BASE_K = kfile("resources:\n- deployment.yaml")
S_PLAIN = CLEAN + "\n" + DEP + "\n" + BASE_K
S_JSON = S_PLAIN
S_CM = (CLEAN + "\n" + DEP_CM + "\n" + kfile("resources:\n- deployment.yaml\nconfigMapGenerator:\n- name: web-config\n  literals:\n  - LOG_LEVEL=info")
        + '\nkubectl apply -k /tmp/app -n "$NS" >/dev/null\n'
        + "kubectl get deployment web -n \"$NS\" -o jsonpath='{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}' > /tmp/.orig-cm")
S_DIFF = (CLEAN + "\n" + DEP + "\n" + kfile("resources:\n- deployment.yaml\nreplicas:\n- name: web\n  count: 1")
          + '\nkubectl apply -k /tmp/app -n "$NS" >/dev/null')
S_IMG = (CLEAN + "\n" + DEP + "\n" + kfile('resources:\n- deployment.yaml\nimages:\n- name: nginx\n  newTag: "1.25"')
         + '\nkubectl apply -k /tmp/app -n "$NS" >/dev/null')
S_BROKEN = (CLEAN + "\n" + DEP + "\n" + kfile("resource:\n- deploy.yaml"))

RENDER = 'kubectl kustomize /tmp/app'

b = SetBuilder(647, 'Kustomize 응용: JSON 패치, secretGenerator, 설정을 바꾸면 롤링되는 원리, diff -k, namespace 지정, 깨진 파일 고치기, images 롤아웃',
               'kustomize 기본기를 익혔다면 이제 운영에서 마주치는 모양을 연습합니다. JSON 패치로 필드 하나만 바꾸기, 비밀번호를 파일 없이 Secret 으로 만들기, 설정을 바꾸면 Deployment 가 알아서 롤링되는 이유, 적용 전에 차이 미리 보기, 네임스페이스와 어노테이션 한꺼번에 붙이기, 틀린 kustomization 파일 고치기, 이미지 태그만 바꿔 롤아웃하기를 직접 해 봅니다.',
               'k8s', 'k8s', 63, 267, '🧩',
               [{"title": "Kustomize 로 선언형 관리", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/"},
                {"title": "kubectl diff", "url": "https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands#diff"},
                {"title": "Deployment 롤링 업데이트", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"}], 7)

# 1
b.nt('JSON 패치로 필드 두 개 바꾸기',
     '`/tmp/app` 에 Deployment(`deployment.yaml`)와 `kustomization.yaml` 이 있습니다. 원본 `deployment.yaml` 은 **건드리지 않고**, kustomization 에서 **JSON 패치(`op`·`path`·`value`)** 로 다음 두 가지를 바꾸세요.\n\n- 복제본 수를 3 으로\n- 첫 번째 컨테이너의 이미지를 `nginx:1.27` 로\n\n그리고 변환 결과(`kubectl kustomize`)를 `/tmp/out.yaml` 에 저장하세요.',
     'kustomization 의 `patches` 항목에 대상(`target`)과 패치 본문을 적습니다. 본문이 `- op: ...` 목록이면 JSON 패치입니다. 컨테이너는 경로에서 번호로 가리킵니다.',
     "cd /tmp/app\ncat >> kustomization.yaml <<'EOF'\npatches:\n- target:\n    kind: Deployment\n    name: web\n  patch: |-\n    - op: replace\n      path: /spec/replicas\n      value: 3\n    - op: replace\n      path: /spec/template/spec/containers/0/image\n      value: nginx:1.27\nEOF\nkubectl kustomize . > /tmp/out.yaml\ncat /tmp/out.yaml\n\n# 전략적 병합 패치는 바꿀 모양의 YAML 을 쓰고, JSON 패치는 '어느 경로를 어떻게(replace/add/remove)' 를 적는다. 목록 안의 항목을 정확히 짚어야 할 때 JSON 패치가 편하다",
     S_JSON, [chk('patches 로 바꿨고 replicas·images 변환기는 쓰지 않았다', "grep -Eq '^(patches|patchesJson6902):' /tmp/app/kustomization.yaml && ! grep -Eq '^(replicas|images):' /tmp/app/kustomization.yaml"),
              chk('JSON 패치 형식(op)으로 적었다', "find /tmp/app \\( -name '*.yaml' -o -name '*.json' \\) ! -name deployment.yaml -exec cat {} + | grep -v '^[[:space:]]*#' | grep -Eq '\"?op\"?:'"),
              chk('변환 결과에 복제본 3 과 새 이미지가 들어 있다', "grep -q 'replicas: 3$' /tmp/out.yaml && grep -q 'image: nginx:1.27$' /tmp/out.yaml"),
              chk('원본 deployment.yaml 은 그대로다', 'grep -q "replicas: 1" /tmp/app/deployment.yaml && grep -qx "        image: nginx" /tmp/app/deployment.yaml'),
              chk('저장한 결과가 지금 kustomization 과 같다', '[ "$(' + RENDER + ')" = "$(cat /tmp/out.yaml)" ]')])
# 2
b.nt('비밀번호를 파일 없이 Secret 으로 만들기',
     '`/tmp/app/kustomization.yaml` 에 **secretGenerator** 를 추가해 이름이 `db-auth` 인 Secret 을 만들고, 키 `password`, 값 `s3cret-pw` 를 넣으세요. 그리고 클러스터에 적용하세요(`kubectl apply -k`).\n\n(이 값은 연습용 가짜입니다. 실제 비밀번호를 kustomization 파일에 평문으로 적어 Git 에 올리면 안 됩니다.)',
     '`configMapGenerator` 와 모양이 같습니다. `name` 과 `literals` 를 적습니다. 생성된 Secret 이름 끝에 해시가 붙는 것도 같습니다.',
     "cd /tmp/app\ncat >> kustomization.yaml <<'EOF'\nsecretGenerator:\n- name: db-auth\n  literals:\n  - password=s3cret-pw\nEOF\nkubectl apply -k . -n \"$NS\"\nkubectl get secret -n \"$NS\"\n\n# secret/db-auth-xxxxxxxx 처럼 이름 끝에 내용 해시가 붙는다. 실무에서는 평문 literals 대신 Git 밖의 파일(files)이나 외부 비밀 관리 도구를 쓴다",
     S_PLAIN, [chk('kustomization 에 생성기로 적었다', "grep -q '^secretGenerator:' /tmp/app/kustomization.yaml"),
               chk('변환 결과의 Secret 이 클러스터에 만들어졌다', '''n=$(kubectl kustomize /tmp/app | awk '/^kind: Secret/{f=1} f&&/^  name:/{print $2; exit}'); echo "$n" | grep -Eq '^db-auth(-|$)' && kubectl get secret "$n" -n "$NS" >/dev/null 2>&1'''),
               chk('Secret 안의 password 값이 맞다', '''n=$(kubectl kustomize /tmp/app | awk '/^kind: Secret/{f=1} f&&/^  name:/{print $2; exit}'); [ -n "$n" ] && [ "$(kubectl get secret "$n" -n "$NS" -o jsonpath='{.data.password}' | base64 -d)" = s3cret-pw ]''')])
# 3
b.nt('설정을 바꾸면 롤링되는 이유',
     'Deployment `web` 이 ConfigMap 생성기(`web-config`)의 값을 환경변수로 받아 쓰고 있고, 이미 적용돼 있습니다. `/tmp/app/kustomization.yaml` 에서 `LOG_LEVEL` 값을 `debug` 로 바꾸고 **다시 적용**하세요.\n\n그러면 Deployment 가 참조하는 ConfigMap **이름이 바뀌어** 새 Pod 가 롤링으로 뜹니다. (처음 이름은 `/tmp/.orig-cm` 에 기록돼 있습니다.)',
     '파일을 고친 뒤 다시 `kubectl apply -k` 를 합니다. 생성기가 만든 ConfigMap 이름은 내용에 따라 달라집니다.',
     "cd /tmp/app\nsed -i 's/LOG_LEVEL=info/LOG_LEVEL=debug/' kustomization.yaml\nkubectl apply -k . -n \"$NS\"\nkubectl get deployment web -n \"$NS\" -o jsonpath='{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}'; echo\ncat /tmp/.orig-cm; echo\nkubectl get configmap -n \"$NS\"\n\n# 같은 이름의 ConfigMap 을 수정하면 Pod 는 환경변수를 다시 읽지 않아 반영이 안 된다. 이름에 해시를 붙여 '새 이름 = Deployment 스펙 변경 = 롤링 업데이트' 로 만든 것이 생성기의 핵심. 옛 ConfigMap 은 남는다(롤백용)",
     S_CM, [chk('kustomization 의 값을 고쳤다', "grep -v '^[[:space:]]*#' /tmp/app/kustomization.yaml | grep -q 'LOG_LEVEL=debug'"),
            chk('Deployment 가 참조하는 ConfigMap 이 지금 kustomization 의 변환 결과와 같다', '''n=$(kubectl get deployment web -n "$NS" -o jsonpath='{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}'); [ -n "$n" ] && [ "$n" = "$(kubectl kustomize /tmp/app | awk '/configMapRef:/{getline; print $2; exit}')" ]'''),
            chk('Deployment 가 참조하는 ConfigMap 이름이 처음과 달라졌다', 'n=$(kubectl get deployment web -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}\'); [ -n "$n" ] && [ "$n" != "$(cat /tmp/.orig-cm)" ]'),
            chk('새 ConfigMap 의 LOG_LEVEL 이 debug 다', 'n=$(kubectl get deployment web -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}\'); [ "$(kubectl get configmap "$n" -n "$NS" -o jsonpath=\'{.data.LOG_LEVEL}\')" = debug ]')])
# 4
b.nt('적용 전에 차이 미리 보기',
     'Deployment `web` 이 복제본 1 개로 적용돼 있습니다. `/tmp/app/kustomization.yaml` 의 `replicas` 항목을 **4 개**로 고친 다음, **적용하지 말고** 클러스터와 달라지는 부분만 `/tmp/diff.txt` 에 저장하세요.\n\n(적용해 버리면 미리 보는 의미가 없으므로 채점은 클러스터가 그대로인지도 봅니다.)',
     '`kubectl` 에 클러스터의 현재 상태와 비교해 보여 주는 하위 명령이 있고, kustomize 디렉터리는 `-k` 로 넘깁니다. 차이가 있으면 종료 코드가 0 이 아닌 점에 놀라지 마세요.',
     "cd /tmp/app\nsed -i 's/count: 1/count: 4/' kustomization.yaml\nkubectl diff -k . -n \"$NS\" > /tmp/diff.txt\ncat /tmp/diff.txt\n\n# 차이가 있으면 종료 코드 1, 없으면 0. -replicas: 1 / +replicas: 4 처럼 바뀔 줄이 나온다. 적용 전에 이걸 보고 의도한 변경만 나가는지 확인하는 습관이 사고를 줄인다",
     S_DIFF, [chk('kustomization 의 복제본 수를 4 로 고쳤다', 'grep -q "count: 4" /tmp/app/kustomization.yaml'),
              chk('차이 결과에 새 복제본 수가 들어 있다', 'grep -q "^+.*replicas: 4" /tmp/diff.txt'),
              chk('클러스터는 아직 그대로(1 개)다', '[ "$(kubectl get deployment web -n "$NS" -o jsonpath=\'{.spec.replicas}\')" = 1 ]')])
# 5
b.nt('네임스페이스와 어노테이션 한꺼번에 붙이기',
     '`/tmp/app/kustomization.yaml` 을 고쳐서, 변환 결과의 **모든 리소스**에\n\n- `metadata.namespace` 가 **지금 쓰고 있는 네임스페이스**(셸 변수 `$NS`)로,\n- 어노테이션 `owner: team-a` 가\n\n붙게 하세요. 변환 결과를 `/tmp/out.yaml` 에 저장하면 됩니다. (클러스터에 적용하지는 않습니다.)',
     '두 가지 모두 kustomization 의 최상위 필드로 한 줄씩 적을 수 있습니다. 네임스페이스 이름은 `echo $NS` 로 확인하세요.',
     "cd /tmp/app\ncat >> kustomization.yaml <<EOF\nnamespace: $NS\ncommonAnnotations:\n  owner: team-a\nEOF\nkubectl kustomize . > /tmp/out.yaml\ncat /tmp/out.yaml\n\n# namespace 변환기는 모든 리소스의 metadata.namespace 를 채우고, commonAnnotations 는 어노테이션을 모든 리소스(과 Pod 템플릿)에 붙인다. 여러 환경에 같은 base 를 쓸 때 overlay 에서 이 두 줄로 구분한다",
     S_PLAIN, [chk('변환 결과에 지금 네임스페이스가 들어 있다', 'grep -q "^  namespace: $NS\\$" /tmp/out.yaml'),
               chk('변환 결과에 어노테이션이 들어 있다', 'grep -q "owner: team-a" /tmp/out.yaml'),
               chk('저장한 결과가 지금 kustomization 과 같다', '[ "$(' + RENDER + ')" = "$(cat /tmp/out.yaml)" ]'),
               chk('원본 deployment.yaml 은 그대로다', '! grep -q "namespace" /tmp/app/deployment.yaml')])
# 6
b.nt('깨진 kustomization 고치기',
     '`/tmp/app` 의 kustomization 이 동작하지 않습니다. `kubectl kustomize /tmp/app` 이 오류를 냅니다. 오류 메시지를 읽고 고쳐서 **Deployment `web` 이 클러스터에 만들어지게** 적용하세요.',
     '오류 메시지에 어느 필드가 문제인지, 어느 파일을 못 찾는지가 나옵니다. 디렉터리의 실제 파일 이름과 비교해 보세요.',
     "cd /tmp/app\nkubectl kustomize .       # unknown field \"resource\"\nls\nsed -i 's/^resource:/resources:/; s/deploy.yaml/deployment.yaml/' kustomization.yaml\nkubectl kustomize . | head\nkubectl apply -k . -n \"$NS\"\n\n# 오류는 한 번에 하나씩 나온다. 필드 이름 오타(resource → resources)를 고치면 다음 오류(없는 파일 deploy.yaml)가 나온다. 둘 다 고쳐야 통과",
     S_BROKEN, [chk('kustomization 이 오류 없이 변환된다', RENDER + ' >/dev/null 2>&1'),
                chk('Deployment web 이 만들어졌다', 'kubectl get deployment web -n "$NS" >/dev/null 2>&1')])
# 7
b.nt('이미지 태그만 바꿔 롤아웃하기',
     'Deployment `web` 이 `nginx:1.25` 로 적용돼 있습니다(kustomization 의 `images`). 태그를 **`1.26`** 으로 바꿔 다시 적용해 새 리비전을 만드세요. 그리고 리비전 2 의 이미지 정보를 `kubectl rollout history` 로 확인해 `/tmp/rev2.txt` 에 저장하세요.\n\n(이미지를 받는 데 시간이 걸릴 수 있습니다. 채점은 Pod 가 뜰 때까지 기다리지 않습니다.)',
     '태그는 kustomization 의 `images` 항목에서 고칩니다. 특정 리비전의 내용은 `rollout history` 에 리비전 번호를 지정하는 옵션이 있습니다.',
     "cd /tmp/app\nsed -i 's/1.25/1.26/' kustomization.yaml\nkubectl apply -k . -n \"$NS\"\nkubectl rollout history deployment/web -n \"$NS\"\nkubectl rollout history deployment/web -n \"$NS\" --revision=2 > /tmp/rev2.txt\ncat /tmp/rev2.txt\n\n# Pod 템플릿(이미지)이 바뀌면 새 리비전이 생긴다. 이미지 태그를 여러 파일에 흩어 적지 않고 kustomization 의 images 한 곳에서 바꾸는 것이 장점",
     S_IMG, [chk('Deployment 의 이미지가 새 태그다', '[ "$(kubectl get deployment web -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].image}\')" = nginx:1.26 ]'),
             chk('kustomization 의 변환 결과가 새 태그다', "[ \"$(kubectl kustomize /tmp/app | grep -c 'image: nginx:1.26')\" = 1 ]"),
             chk('리비전이 2 가 됐다', '[ "$(kubectl get deployment web -n "$NS" -o jsonpath=\'{.metadata.annotations.deployment\\.kubernetes\\.io/revision}\')" = 2 ]'),
             chk('리비전 2 의 이미지 정보를 저장했다', 'grep -q "nginx:1.26" /tmp/rev2.txt')])
# 8
b.choice('설정 이름에 해시가 붙는 까닭', 'configMapGenerator 로 만든 ConfigMap 은 이름 끝에 해시가 붙고, Deployment 안의 참조도 자동으로 그 이름으로 바뀝니다. 해시를 붙이는 가장 큰 이유는?', '3번 실습에서 값을 바꾼 뒤 Deployment 에 무슨 일이 일어났는지 떠올려 보세요.',
         ['내용이 바뀌면 이름이 바뀌어 새 설정으로 롤링 업데이트가 일어나게 하려고', 'ConfigMap 이름이 클러스터 전체에서 겹치지 않게 하려고', '해시가 있어야 ConfigMap 을 환경변수로 쓸 수 있게 되어서', 'ConfigMap 의 내용을 사람이 읽지 못하게 암호화하려고'], 0,
         '같은 이름의 ConfigMap 내용만 고치면 이미 떠 있는 Pod 는 환경변수를 다시 읽지 않아 반영되지 않습니다. 이름에 내용 해시를 붙이면 값이 바뀔 때 Deployment 가 참조하는 이름이 바뀌고, 그것이 Pod 템플릿 변경이라 롤링 업데이트가 일어납니다. 이름 중복 방지나 암호화가 목적이 아니며, 해시와 환경변수 사용은 무관합니다.')
# 9
b.fill('적용 전 미리 보기', '`overlays/prod` 를 클러스터에 적용했을 때 **현재 상태와 무엇이 달라지는지** 실제로 바꾸지 않고 보여 주는 명령을 완성하세요.', '적용 전에 비교하는 명령을 떠올려 보세요.',
       'kubectl {0} -k overlays/prod', ['diff', 'apply', 'delete', 'get', 'replace'], [0],
       '`kubectl diff -k` 는 kustomize 결과를 클러스터의 현재 상태와 비교해 달라질 줄만 보여 주며 아무것도 바꾸지 않습니다. `apply` 와 `replace` 는 실제로 바꾸고, `delete` 는 지우며, `get -k` 는 이미 있는 리소스를 조회할 뿐 비교하지 않습니다.')
# 10
b.order('kustomize 로 안전하게 배포하는 순서', 'kustomization.yaml 을 고친 뒤 클러스터에 반영하고 마무리하는 순서로 놓으세요. 먼저 변환 결과를 눈으로 본 뒤, 그 결과를 클러스터와 비교합니다.', '미리 확인하는 단계가 적용보다 앞서고, 적용 뒤에는 결과를 기다려 확인합니다.',
         ['kubectl apply -k 로 적용한다', 'kubectl rollout status 로 롤아웃이 끝났는지 확인한다', 'kubectl kustomize 로 변환 결과를 눈으로 확인한다', 'kubectl diff -k 로 클러스터와의 차이를 확인한다'], [2, 3, 0, 1],
         '먼저 변환 결과가 의도대로 나오는지 보고(kustomize), 클러스터와 무엇이 달라지는지 확인(diff)한 뒤 적용(apply)하고, 마지막으로 롤아웃이 끝났는지 기다려 확인(rollout status)합니다.')

if __name__ == '__main__':
    preview(b)
