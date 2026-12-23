import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 667: Kustomize 겹치기 — base 위에 환경 overlay, configMapGenerator behavior: merge, generatorOptions, replacements, components, labelSelector 로 패치 대상 고르기, env 목록 병합.
# 비교한 세트: 482(namePrefix·images·replicas·labels·configMapGenerator·patches·apply/delete -k), 647(JSON 패치·secretGenerator·해시 롤링·diff -k·namespace/commonAnnotations·깨진 파일·images 롤아웃),
#   645(ConfigMap 반영), 346/342(YAML 묶기). 위 세트에 없는 것: ../base 를 가리키는 overlay(1), 생성기 behavior: merge(2), generatorOptions(3), replacements(4), Component(5), target.labelSelector(6), 전략적 병합의 env 목록 병합(7).
#   Pod 스펙 쪽(readOnlyRootFilesystem 481, $(VAR) 483, hostAliases 489, change-cause 345/496, revisionHistoryLimit 496, preStop 26, init 22/375, topologySpread 494, pullPolicy 493)은 이미 있어 제외했다.
# 이미지 받기는 기다리지 않는다(체크는 스펙과 렌더 결과만 본다). 학습자 셸의 기본 네임스페이스는 세션 네임스페이스($NS).

CLEAN = ("rm -rf /tmp/kz /tmp/kz-chk /tmp/*.txt; "
         'kubectl delete deployment --all -n "$NS" --ignore-not-found --wait=false >/dev/null 2>&1; '
         'for x in $(kubectl get configmap -n "$NS" -o name 2>/dev/null | grep -v kube-root-ca); do kubectl delete "$x" -n "$NS" --ignore-not-found --wait=false >/dev/null 2>&1; done; '
         "mkdir -p /tmp/kz")

def F(path, body):
    d = path.rsplit('/', 1)[0]
    return "mkdir -p " + d + "\ncat > " + path + " <<'EOF'\n" + body + "\nEOF"

def dep(name='web', replicas=1, labels='', extra=''):
    meta = "  labels:\n" + labels if labels else ""
    return f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
{meta}spec:
  replicas: {replicas}
  selector:
    matchLabels:
      app: {name}
  template:
    metadata:
      labels:
        app: {name}
    spec:
      containers:
      - name: web
        image: nginx
        resources:
          requests: {{cpu: 10m, memory: 16Mi}}
          limits: {{cpu: 50m, memory: 32Mi}}
{extra}"""

BASE1 = F('/tmp/kz/base/deployment.yaml', dep()) + "\n" + F('/tmp/kz/base/kustomization.yaml', "resources:\n- deployment.yaml")
S_OVERLAY = CLEAN + "\n" + BASE1 + "\nmkdir -p /tmp/kz/overlays/prod"

ENVFROM = "        envFrom:\n        - configMapRef:\n            name: app-config\n"
S_MERGE = (CLEAN + "\n" + F('/tmp/kz/base/deployment.yaml', dep(extra=ENVFROM))
           + "\n" + F('/tmp/kz/base/kustomization.yaml', "resources:\n- deployment.yaml\nconfigMapGenerator:\n- name: app-config\n  literals:\n  - LOG_LEVEL=info\n  - REGION=seoul")
           + "\nmkdir -p /tmp/kz/overlays/prod")
S_OPTS = (CLEAN + "\n" + F('/tmp/kz/deployment.yaml', dep(extra=ENVFROM))
          + "\n" + F('/tmp/kz/kustomization.yaml', "resources:\n- deployment.yaml\nconfigMapGenerator:\n- name: app-config\n  literals:\n  - LOG_LEVEL=info"))
S_REPL = (CLEAN + "\n" + F('/tmp/kz/deployment.yaml', dep(extra="        env:\n        - name: APP_VERSION\n          value: placeholder\n"))
          + "\n" + F('/tmp/kz/configmap.yaml', "apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: app-meta\ndata:\n  version: v7")
          + "\n" + F('/tmp/kz/kustomization.yaml', "resources:\n- deployment.yaml\n- configmap.yaml"))
S_COMP = (S_OVERLAY + "\n" + F('/tmp/kz/components/metrics/patch.yaml',
          "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: web\nspec:\n  template:\n    metadata:\n      annotations:\n        example.com/scrape: \"true\"\n    spec:\n      containers:\n      - name: web\n        env:\n        - name: METRICS\n          value: \"on\""))
def tdep(n, tier): return dep(n, 1, f"    tier: {tier}\n")
S_SEL = (CLEAN + "\n" + F('/tmp/kz/deployment.yaml', tdep('web', 'front') + "\n---\n" + tdep('api', 'front') + "\n---\n" + tdep('worker', 'back'))
         + "\n" + F('/tmp/kz/kustomization.yaml', "resources:\n- deployment.yaml"))
S_ENV = (CLEAN + "\n" + F('/tmp/kz/deployment.yaml', dep(extra='        env:\n        - name: A\n          value: "1"\n        - name: B\n          value: "2"\n'))
         + "\n" + F('/tmp/kz/kustomization.yaml', "resources:\n- deployment.yaml"))

# 렌더 결과에서 CM 이름
CMNAME = "kubectl kustomize /tmp/kz/overlays/prod | awk '/^kind: ConfigMap/{f=1} f&&/^  name:/{print $2; exit}'"
REPLS = "awk '/^kind: Deployment/{d=1} d&&/^  name:/{n=$2} d&&/^  replicas:/{print n\"=\"$2; d=0}'"

b = SetBuilder(667, 'Kustomize 겹치기: 환경별 overlay, 설정 병합, generatorOptions, replacements, components, 대상 고르기, env 목록 병합',
               'kustomize 는 base 위에 환경별 overlay 를 겹쳐 쓸 때 진가가 나옵니다. ../base 를 가리키는 overlay 만들기, 생성한 ConfigMap 을 overlay 에서 병합하기, 이름 해시를 끄고 라벨 붙이기, 한 오브젝트의 값을 다른 곳에 복사하는 replacements, 재사용 조각인 component, 라벨로 패치 대상 고르기, 환경 변수 목록을 이름 기준으로 합치기를 직접 해 봅니다.',
               'k8s', 'k8s', 63, 271, '🧱',
               [{"title": "Kustomize 로 선언형 관리", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/"},
                {"title": "Kustomize replacements", "url": "https://kubectl.docs.kubernetes.io/references/kustomize/kustomization/replacements/"},
                {"title": "Kustomize components", "url": "https://kubectl.docs.kubernetes.io/guides/config_management/components/"}], 11)

# 1
b.nt('base 위에 prod 겹치기',
     '`/tmp/kz/base` 에 Deployment `web`(복제본 1)과 kustomization 이 있습니다. 비어 있는 `/tmp/kz/overlays/prod` 에 **kustomization.yaml** 을 만들어 다음을 하세요.\n\n- base 를 가져온다 (base 파일은 **건드리지 않는다**)\n- 이름 **끝에 `-prod`** 를 붙인다\n- 복제본 수를 **2** 로 바꾼다\n\n그리고 이 overlay 를 클러스터에 적용하세요.',
     'overlay 의 `resources` 에는 파일뿐 아니라 **다른 kustomization 폴더의 상대 경로**도 쓸 수 있습니다. 이름에 접두사를 붙이는 변환기의 짝꿍(끝에 붙이는 것)이 있습니다.',
     "cat > /tmp/kz/overlays/prod/kustomization.yaml <<'EOF'\nresources:\n- ../../base\nnameSuffix: -prod\nreplicas:\n- name: web\n  count: 2\nEOF\nkubectl kustomize /tmp/kz/overlays/prod\nkubectl apply -k /tmp/kz/overlays/prod -n \"$NS\"\nkubectl get deployment -n \"$NS\"\n\n# base 는 공통, overlay 는 환경마다 다른 부분만 적는다. 같은 base 로 overlays/dev 도 만들 수 있다. replicas 변환기의 name 은 접미사가 붙기 전 원래 이름이다",
     S_OVERLAY, [chk('overlay 가 ../../base 를 가져온다', "grep -v '^[[:space:]]*#' /tmp/kz/overlays/prod/kustomization.yaml | grep -Eq '\\.\\./\\.\\./base'"),
                 chk('변환 결과의 이름과 복제본 수가 맞다', '[ "$(kubectl kustomize /tmp/kz/overlays/prod | ' + REPLS + ')" = "web-prod=2" ]'),
                 chk('base 는 그대로다', 'grep -q "replicas: 1" /tmp/kz/base/deployment.yaml && [ "$(kubectl kustomize /tmp/kz/base | ' + REPLS + ')" = "web=1" ]'),
                 chk('클러스터에 web-prod 가 복제본 2 로 있다', '[ "$(kubectl get deployment web-prod -n "$NS" -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = 2 ]')])
# 2
b.nt('base 의 설정을 overlay 에서 일부만 바꾸기',
     '`/tmp/kz/base` 의 kustomization 은 `app-config` ConfigMap 을 생성합니다(`LOG_LEVEL=info`, `REGION=seoul`). `/tmp/kz/overlays/prod/kustomization.yaml` 을 만들어 base 를 가져오고, **`LOG_LEVEL` 만 `warn` 으로** 바꾸되 **`REGION` 은 그대로 남기세요.** ConfigMap 이 두 개로 늘어나면 안 됩니다. 그리고 적용하세요.',
     '같은 이름의 생성기를 overlay 에 또 적으면 그냥은 충돌합니다. 생성기에는 이미 있는 것을 어떻게 다룰지 정하는 항목이 있습니다. 통째로 바꾸는 것과 합치는 것은 다릅니다.',
     "cat > /tmp/kz/overlays/prod/kustomization.yaml <<'EOF'\nresources:\n- ../../base\nconfigMapGenerator:\n- name: app-config\n  behavior: merge\n  literals:\n  - LOG_LEVEL=warn\nEOF\nkubectl kustomize /tmp/kz/overlays/prod\nkubectl apply -k /tmp/kz/overlays/prod -n \"$NS\"\n\n# behavior 는 create(기본)·replace(통째로 교체: REGION 이 사라진다)·merge(키 단위로 합침). merge 로도 해시 이름은 새 내용 기준으로 다시 계산돼 Deployment 의 참조도 따라 바뀐다",
     S_MERGE, [chk('overlay 가 base 를 가져온다', "grep -v '^[[:space:]]*#' /tmp/kz/overlays/prod/kustomization.yaml | grep -Eq '\\.\\./\\.\\./base'"),
               chk('ConfigMap 이 하나이고 LOG_LEVEL 은 warn, REGION 은 그대로다', 'o=$(kubectl kustomize /tmp/kz/overlays/prod); [ "$(echo "$o" | grep -c "^kind: ConfigMap")" = 1 ] && echo "$o" | grep -q "LOG_LEVEL: warn" && echo "$o" | grep -q "REGION: seoul"'),
               chk('base 는 그대로다', 'grep -q "LOG_LEVEL=info" /tmp/kz/base/kustomization.yaml && grep -q "REGION=seoul" /tmp/kz/base/kustomization.yaml'),
               chk('Deployment 가 그 ConfigMap 을 가리킨다', 'o=$(kubectl kustomize /tmp/kz/overlays/prod); n=$(' + CMNAME + '); [ -n "$n" ] && echo "$o" | grep -q "name: $n$" && [ "$(echo "$o" | grep -c "name: $n$")" -ge 2 ]'),
               chk('클러스터의 ConfigMap 값이 맞다', 'n=$(' + CMNAME + '); [ -n "$n" ] && [ "$(kubectl get configmap "$n" -n "$NS" -o jsonpath=\'{.data.LOG_LEVEL}-{.data.REGION}\' 2>/dev/null)" = warn-seoul ]')])
# 3
b.nt('ConfigMap 이름에서 해시 빼고 라벨 붙이기',
     '`/tmp/kz` 의 kustomization 은 `app-config` ConfigMap 을 생성하는데, 이름 끝에 해시가 붙어 외부 도구가 이름으로 찾지 못합니다. `kustomization.yaml` 에 **생성기 공통 옵션**을 적어 다음을 만족시키고 적용하세요.\n\n- ConfigMap 이름이 **정확히 `app-config`** (해시 없음)\n- 라벨 **`tier: config`** 가 붙는다\n\n(생성기 항목 안에 옵션을 흩어 적지 말고 공통 옵션 하나로 하세요.)',
     '생성기들이 공통으로 쓰는 옵션 묶음이 kustomization 최상위에 있습니다. 거기에 이름 해시를 끄는 항목과 라벨 항목이 있습니다.',
     "cd /tmp/kz\ncat >> kustomization.yaml <<'EOF'\ngeneratorOptions:\n  disableNameSuffixHash: true\n  labels:\n    tier: config\nEOF\nkubectl kustomize .\nkubectl apply -k . -n \"$NS\"\nkubectl get configmap app-config -n \"$NS\" --show-labels\n\n# 해시를 끄면 이름이 고정되는 대신 ConfigMap 이 바뀌어도 Deployment 가 저절로 롤링되지 않는다. 고정 이름이 꼭 필요할 때만 쓴다",
     S_OPTS, [chk('generatorOptions 로 적었다', "grep -v '^[[:space:]]*#' /tmp/kz/kustomization.yaml | grep -q '^generatorOptions:' && grep -v '^[[:space:]]*#' /tmp/kz/kustomization.yaml | grep -q 'disableNameSuffixHash'"),
              chk('변환 결과 ConfigMap 이름이 app-config 이고 라벨이 있다', 'o=$(kubectl kustomize /tmp/kz); echo "$o" | grep -qx "  name: app-config" && echo "$o" | grep -q "tier: config"'),
              chk('Deployment 의 참조 이름도 맞다', 'kubectl kustomize /tmp/kz | grep -qx "            name: app-config"'),
              chk('클러스터의 ConfigMap 에 라벨이 붙었다', '[ "$(kubectl get configmap app-config -n "$NS" -o jsonpath=\'{.metadata.labels.tier}\' 2>/dev/null)" = config ]')])
# 4
b.nt('ConfigMap 의 값을 Deployment 로 복사하기: replacements',
     '`/tmp/kz` 에는 Deployment `web` 과 ConfigMap `app-meta`(`data.version: v7`)가 있습니다. Deployment 의 환경 변수 `APP_VERSION` 은 `placeholder` 라는 가짜 값입니다.\n\n`kustomization.yaml` 에 **replacements** 를 적어, 변환 결과의 `APP_VERSION` 이 **ConfigMap 의 `version` 값**이 되게 하세요. 값 `v7` 을 Deployment 에 직접 적으면 안 됩니다. (ConfigMap 을 `v8` 로 바꾸면 결과도 따라 바뀌어야 합니다.)',
     '`replacements` 에는 값을 가져올 곳(`source`)과 넣을 곳(`targets`)을 적습니다. 경로는 점으로 잇고, 목록 안의 항목은 `[name=...]` 로 고릅니다.',
     "cd /tmp/kz\ncat >> kustomization.yaml <<'EOF'\nreplacements:\n- source:\n    kind: ConfigMap\n    name: app-meta\n    fieldPath: data.version\n  targets:\n  - select:\n      kind: Deployment\n      name: web\n    fieldPaths:\n    - spec.template.spec.containers.[name=web].env.[name=APP_VERSION].value\nEOF\nkubectl kustomize . | grep -A1 APP_VERSION\n\n# 이미지 태그·포트 번호처럼 한 곳에서 정하고 여러 곳에 퍼뜨릴 값을 쓸 때 편하다. 원본 Deployment 는 placeholder 그대로이고 결과만 바뀐다",
     S_REPL, [chk('replacements 로 적었다', "grep -v '^[[:space:]]*#' /tmp/kz/kustomization.yaml | grep -q '^replacements:'"),
              chk('원본 Deployment 에 값을 직접 적지 않았다', 'grep -q "value: placeholder" /tmp/kz/deployment.yaml'),
              chk('변환 결과의 APP_VERSION 이 ConfigMap 값이다', '[ "$(kubectl kustomize /tmp/kz | awk \'/name: APP_VERSION/{getline; print $2}\')" = v7 ]'),
              chk('ConfigMap 값을 바꾸면 결과도 바뀐다', 'rm -rf /tmp/kz-chk; cp -r /tmp/kz /tmp/kz-chk && sed -i "s/v7/v8/" /tmp/kz-chk/configmap.yaml; r=$(kubectl kustomize /tmp/kz-chk | awk \'/name: APP_VERSION/{getline; print $2}\'); rm -rf /tmp/kz-chk; [ "$r" = v8 ]')])
# 5
b.nt('재사용 조각 만들기: component',
     '`/tmp/kz/components/metrics/patch.yaml` 은 Deployment `web` 에 어노테이션과 환경 변수 `METRICS` 를 더하는 패치입니다. 이 패치를 **어느 환경에나 끼워 쓸 수 있는 component** 로 만드세요.\n\n- `/tmp/kz/components/metrics/kustomization.yaml` 을 만들어 위 패치를 적용하는 **Component** 로 정의\n- `/tmp/kz/overlays/prod/kustomization.yaml` 에서 base 와 함께 이 component 를 가져오기\n\nbase 에는 패치가 섞이면 안 됩니다.',
     'component 는 `kind` 가 일반 kustomization 과 다릅니다(apiVersion 도 다른 그룹을 씁니다). 가져오는 쪽에는 `resources` 와 별개의 항목이 있습니다.',
     "cat > /tmp/kz/components/metrics/kustomization.yaml <<'EOF'\napiVersion: kustomize.config.k8s.io/v1alpha1\nkind: Component\npatches:\n- path: patch.yaml\nEOF\ncat > /tmp/kz/overlays/prod/kustomization.yaml <<'EOF'\nresources:\n- ../../base\ncomponents:\n- ../../components/metrics\nEOF\nkubectl kustomize /tmp/kz/overlays/prod\n\n# component 는 resources 없이 변환기(패치·라벨 등)만 담은 조각이라 단독으로는 렌더할 수 없다. dev 에는 빼고 prod 에만 끼우는 식으로 고른다",
     S_COMP, [chk('component 가 Component 종류다', "grep -v '^[[:space:]]*#' /tmp/kz/components/metrics/kustomization.yaml | grep -q '^kind: Component'"),
              chk('component 안에 패치가 적혀 있다', "grep -v '^[[:space:]]*#' /tmp/kz/components/metrics/kustomization.yaml | grep -Eq '^(patches|patchesStrategicMerge):'"),
              chk('overlay 가 component 를 가져온다', "grep -v '^[[:space:]]*#' /tmp/kz/overlays/prod/kustomization.yaml | grep -q '^components:' && grep -v '^[[:space:]]*#' /tmp/kz/overlays/prod/kustomization.yaml | grep -q 'components/metrics'"),
              chk('결과에 패치가 적용됐다', 'o=$(kubectl kustomize /tmp/kz/overlays/prod); echo "$o" | grep -q "example.com/scrape" && echo "$o" | grep -q "name: METRICS"'),
              chk('base 에는 패치가 섞이지 않았다', '! kubectl kustomize /tmp/kz/base | grep -q "METRICS"')])
# 6
b.nt('라벨로 패치할 대상 고르기',
     '`/tmp/kz/deployment.yaml` 에는 Deployment 세 개가 있습니다. `web`·`api` 는 라벨 `tier: front`, `worker` 는 `tier: back` 이고 모두 복제본 1 입니다.\n\n`kustomization.yaml` 에 **패치 하나**를 적어 **`tier: front` 인 것만** 복제본을 3 으로 바꾸세요. 이름을 하나씩 나열하지 말고 **라벨로** 대상을 고릅니다. 원본 파일은 그대로 두세요.',
     '패치의 `target` 에는 이름뿐 아니라 라벨 조건으로 고르는 항목도 있습니다. 대상이 여럿이면 패치 본문은 경로로 값을 지정하는 쪽이 쓰기 편합니다.',
     "cd /tmp/kz\ncat >> kustomization.yaml <<'EOF'\npatches:\n- target:\n    kind: Deployment\n    labelSelector: tier=front\n  patch: |-\n    - op: replace\n      path: /spec/replicas\n      value: 3\nEOF\nkubectl kustomize . | " + REPLS + "\n\n# 대상 선택은 group·version·kind·name(정규식 가능)·namespace·labelSelector·annotationSelector 로 한다. 이름 목록을 쓰면 새 Deployment 가 생길 때마다 파일을 고쳐야 한다",
     S_SEL, [chk('패치의 대상을 라벨로 골랐다', "grep -v '^[[:space:]]*#' /tmp/kz/kustomization.yaml | grep -Eq 'labelSelector: *\"?tier=front\"?[[:space:]]*$'"),
             chk('web·api 는 3, worker 는 1 이다', '[ "$(kubectl kustomize /tmp/kz | ' + REPLS + ' | sort | tr "\\n" " ")" = "api=3 web=3 worker=1 " ]'),
             chk('원본 파일은 그대로다', '[ "$(grep -c "replicas: 1" /tmp/kz/deployment.yaml)" = 3 ]'),
             chk('이름을 나열하지 않았다', "! grep -v '^[[:space:]]*#' /tmp/kz/kustomization.yaml | grep -Eq 'name: *(web|api|worker)'")])
# 7
b.nt('환경 변수 목록을 이름 기준으로 합치기',
     '`/tmp/kz/deployment.yaml` 의 컨테이너에는 환경 변수 `A=1`, `B=2` 가 있습니다. 원본은 그대로 두고 `kustomization.yaml` 의 **패치**로 `B` 를 `9` 로 바꾸고 `C=3` 을 **추가**하세요. `A` 는 남아 있어야 합니다. (패치 본문은 바꿀 부분만 YAML 로 적는 방식을 쓰세요.)',
     '목록 안의 항목을 이름으로 알아보고 합치는 병합 방식이 있습니다. 패치에 컨테이너 이름을 적어야 어느 컨테이너인지 알 수 있고, 적지 않은 항목은 그대로 남습니다.',
     "cd /tmp/kz\ncat >> kustomization.yaml <<'EOF'\npatches:\n- patch: |-\n    apiVersion: apps/v1\n    kind: Deployment\n    metadata:\n      name: web\n    spec:\n      template:\n        spec:\n          containers:\n          - name: web\n            env:\n            - name: B\n              value: \"9\"\n            - name: C\n              value: \"3\"\nEOF\nkubectl kustomize . | grep -A1 'name: [ABC]$'\n\n# 전략적 병합은 컨테이너·env 같은 목록을 name 으로 짝지어 합친다(A 유지, B 교체, C 추가). 같은 일을 JSON 패치로 하면 번호 위치를 정확히 알아야 한다",
     S_ENV, [chk('kustomization 의 patches 로 바꿨다', "grep -v '^[[:space:]]*#' /tmp/kz/kustomization.yaml | grep -Eq '^(patches|patchesStrategicMerge):'"),
             chk('결과의 환경 변수가 A=1 B=9 C=3 이다', '[ "$(kubectl kustomize /tmp/kz | awk \'/^ *- name: [ABC]$/{n=$3; getline; v=$2; gsub(/"/,"",v); print n"="v}\' | sort | tr "\\n" " ")" = "A=1 B=9 C=3 " ]'),
             chk('원본 deployment.yaml 은 그대로다', 'grep -q "value: \\"2\\"" /tmp/kz/deployment.yaml && ! grep -q "name: C" /tmp/kz/deployment.yaml')])
# 8
b.choice('behavior: replace 와 merge', 'base 의 `app-config` 생성기에 `LOG_LEVEL`·`REGION` 이 있습니다. overlay 에서 같은 이름의 생성기에 `LOG_LEVEL=warn` 만 적고 `behavior: replace` 를 쓰면 결과는?', '2번 실습을 떠올려 보세요. 합치는 것과 바꾸는 것의 차이입니다.',
         ['`LOG_LEVEL=warn` 만 있는 ConfigMap 이 되어 `REGION` 이 사라진다', '`LOG_LEVEL` 은 warn 으로 바뀌고 `REGION` 은 그대로 남는다', '이름이 같아 오류가 나므로 ConfigMap 이 만들어지지 않는다', 'base 와 overlay 의 ConfigMap 이 각각 하나씩 총 두 개가 된다'], 0,
         '`replace` 는 base 의 같은 이름 ConfigMap 을 overlay 의 내용으로 **통째로 교체**하므로 적지 않은 키는 사라집니다. 키 단위로 합치려면 `merge` 를 씁니다. 이미 있는 이름에 `behavior` 없이 적으면 기본값 `create` 때문에 충돌 오류가 납니다.')
# 9
b.fill('component 파일의 종류', 'component 로 쓰는 kustomization.yaml 의 첫머리를 완성하세요.', '일반 kustomization 과 구별되는 한 단어입니다.',
       'apiVersion: kustomize.config.k8s.io/v1alpha1\nkind: {0}', ['Component', 'Kustomization', 'Overlay', 'Patch', 'Transformer'], [0],
       '`kind: Component` 로 정의한 폴더는 `resources` 대신 변환기만 담은 재사용 조각이고, overlay 의 `components` 항목으로 끼워 씁니다. `Kustomization` 은 일반 kustomization 의 종류이고, Overlay·Patch 는 kustomize 의 파일 종류가 아닙니다. Transformer 는 플러그인 설정에 쓰는 이름입니다.')
# 10
b.order('환경 overlay 를 배포하는 순서', '`overlays/prod` 를 새로 만들어 배포합니다. **작성 → 렌더 결과 눈으로 확인 → 클러스터와의 차이 확인 → 적용** 순서로 놓으세요.', '클러스터를 바꾸는 단계가 무엇인지 먼저 가려 보세요.',
         ['`kubectl diff -k overlays/prod` 로 클러스터와 달라지는 부분 확인', '`overlays/prod/kustomization.yaml` 에 base 와 바꿀 부분 작성', '`kubectl apply -k overlays/prod` 로 적용', '`kubectl kustomize overlays/prod` 로 렌더 결과 확인'], [1, 3, 0, 2],
         '파일을 쓴 뒤 렌더 결과로 의도한 모양인지 보고, `diff -k` 로 클러스터에서 실제로 바뀔 부분만 확인한 다음 마지막에 적용합니다. 적용이 가장 뒤이고, 확인 단계는 클러스터를 바꾸지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    6: '''# target 에 이름 대신 labelSelector 를 적고, 바꿀 자리를 경로로 가리킨다
```edit /tmp/kz/kustomization.yaml
 resources:
 - deployment.yaml
+patches:
+- target:
+    kind: Deployment
+    labelSelector: tier=front
+  patch: |-
+    - op: replace
+      path: /spec/replicas
+      value: 3
```

kubectl kustomize /tmp/kz | grep -E '^  name:|replicas:'

# web 과 api 만 3 이고 worker 는 1 이다
# 대상 선택은 group·version·kind·name(정규식 가능)·namespace·labelSelector·annotationSelector 로 한다. 이름 목록을 쓰면 새 Deployment 가 생길 때마다 파일을 고쳐야 한다''',
})

if __name__ == '__main__':
    preview(b)
