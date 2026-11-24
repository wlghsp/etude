import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 631: kubeconfig 읽고 다루기. 근거: docs/research/content_gap_2026-11-19/gap_k8s.md 권장(kubeconfig·인증서 읽기)
# 학습자 자신의 kubeconfig 를 고치면 터미널이 클러스터에 못 닿을 수 있어, 연습은 샘플 파일(/tmp/kc)에 --kubeconfig 로 한다.
# kubectl config 하위 명령은 서버에 접속하지 않으므로 샘플의 주소(192.0.2.x)가 닿지 않아도 된다. 마지막 실습만 내 실제 설정을 읽기만 한다.

KC = """apiVersion: v1
kind: Config
clusters:
- name: dev
  cluster:
    server: https://192.0.2.10:6443
    certificate-authority-data: Q0EtREVW
- name: prod
  cluster:
    server: https://192.0.2.20:6443
    certificate-authority-data: Q0EtUFJPRA==
users:
- name: dev-admin
  user:
    token: tok-dev-0001
- name: prod-reader
  user:
    token: tok-prod-0002
contexts:
- name: dev
  context:
    cluster: dev
    user: dev-admin
- name: prod
  context:
    cluster: prod
    user: prod-reader
    namespace: shop
current-context: dev
"""
KC2 = """apiVersion: v1
kind: Config
clusters:
- name: stage
  cluster:
    server: https://192.0.2.30:6443
users:
- name: stage-admin
  user:
    token: tok-stage-0003
contexts:
- name: stage
  context:
    cluster: stage
    user: stage-admin
current-context: stage
"""
BASE = "rm -rf /tmp/*.txt /tmp/kc /tmp/kc2 /tmp/merged\ncat > /tmp/kc <<'EOF'\n" + KC + "EOF\n"
S1 = BASE + "true"
S6 = BASE + "cat > /tmp/kc2 <<'EOF'\n" + KC2 + "EOF\ntrue"

K = 'kubectl config --kubeconfig /tmp/kc'

b = SetBuilder(631, 'kubeconfig 읽고 다루기: 클러스터·사용자·컨텍스트, 지금 어디에 붙었나, 컨텍스트 전환·추가, 여러 파일 합치기',
               'kubectl 이 어느 클러스터에 누구로 접속할지는 kubeconfig 파일이 정합니다. 운영과 개발 클러스터를 함께 다루다 보면 "지금 어느 클러스터에 명령을 보내는가"를 헷갈려 사고가 납니다. 샘플 kubeconfig(`/tmp/kc`)에서 클러스터·사용자·컨텍스트를 읽고, 컨텍스트를 바꾸고, 새 컨텍스트를 만들고, 두 파일을 하나로 합칩니다. 마지막으로 내 터미널의 실제 설정을 읽어 봅니다. 연습 파일은 `--kubeconfig /tmp/kc` 로 지정해 내 설정을 건드리지 않습니다.',
               'k8s', 'k8s', 29, 996, '🗝️',
               [{"title": "kubeconfig 로 여러 클러스터 접근", "url": "https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/"}, {"title": "kubectl config", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_config/"}], 4)

b.nt('지금 컨텍스트가 가리키는 서버', '`/tmp/kc` 는 클러스터 두 개(`dev`, `prod`)가 들어 있는 kubeconfig 입니다. 이 파일의 **현재 컨텍스트가 쓰는 클러스터의 API 서버 주소**를 `/tmp/server.txt` 에 저장하세요. (주소만, 예: `https://...:6443`)',
     '설정을 보여 주는 하위 명령에 현재 컨텍스트에 관련된 부분만 남기는 옵션이 있습니다. 그다음 jsonpath 로 서버 주소만 꺼내세요.',
     "kubectl config --kubeconfig /tmp/kc current-context\nkubectl config --kubeconfig /tmp/kc view --minify -o jsonpath='{.clusters[0].cluster.server}' > /tmp/server.txt\ncat /tmp/server.txt\n\n# --minify 는 현재 컨텍스트와 그 컨텍스트가 쓰는 클러스터·사용자만 남긴다",
     S1, [chk('저장한 주소가 맞다', '[ "$(tr -d "[:space:]" < /tmp/server.txt)" = https://192.0.2.10:6443 ]')])

b.nt('컨텍스트 목록', '`/tmp/kc` 에 정의된 **컨텍스트의 이름**을 이름순으로 한 줄에 하나씩 `/tmp/contexts.txt` 에 저장하세요. (이름만)',
     '컨텍스트 목록을 보여 주는 하위 명령에 이름만 출력하는 형식이 있습니다.',
     "kubectl config --kubeconfig /tmp/kc get-contexts\nkubectl config --kubeconfig /tmp/kc get-contexts -o name | sort > /tmp/contexts.txt\ncat /tmp/contexts.txt\n\n# 표 형식에서는 현재 컨텍스트 앞에 * 가 붙는다",
     S1, [chk('목록이 맞다', '[ "$(tr "\\n" " " < /tmp/contexts.txt | xargs)" = "dev prod" ]')])

b.nt('컨텍스트 바꾸기', '`/tmp/kc` 의 현재 컨텍스트를 `prod` 로 바꾸세요. (다른 내용은 그대로)',
     '현재 컨텍스트를 "사용"한다는 뜻의 하위 명령이 있습니다.',
     "kubectl config --kubeconfig /tmp/kc use-context prod\nkubectl config --kubeconfig /tmp/kc current-context\n\n# 운영 컨텍스트로 바꾼 뒤에는 명령이 운영 클러스터로 간다. 프롬프트에 현재 컨텍스트를 띄우거나, 운영은 읽기 전용 사용자로 두는 습관이 사고를 줄인다",
     S1, [chk('현재 컨텍스트가 바뀌었다', '[ "$(' + K + ' current-context)" = prod ]'),
          chk('컨텍스트가 그대로 두 개다', '[ "$(' + K + ' get-contexts -o name | wc -l)" = 2 ]')])

b.nt('컨텍스트의 기본 네임스페이스', '`dev` 컨텍스트로 명령할 때마다 `-n shop` 을 붙이는 것이 번거롭습니다. `/tmp/kc` 의 **`dev` 컨텍스트의 기본 네임스페이스**를 `shop` 으로 정하세요. (클러스터·사용자는 그대로)',
     '컨텍스트의 항목을 정하는 하위 명령에 컨텍스트 이름과 네임스페이스 옵션을 줍니다. 현재 컨텍스트가 아닌 이름을 지정할 수 있습니다.',
     "kubectl config --kubeconfig /tmp/kc set-context dev --namespace shop\nkubectl config --kubeconfig /tmp/kc get-contexts\n\n# 현재 컨텍스트라면 set-context --current --namespace shop 으로도 된다",
     S1, [chk('dev 의 네임스페이스가 shop 이다', '[ "$(' + K + ' view -o jsonpath=\'{.contexts[?(@.name=="dev")].context.namespace}\')" = shop ]'),
          chk('dev 의 클러스터·사용자가 그대로다', '[ "$(' + K + ' view -o jsonpath=\'{.contexts[?(@.name=="dev")].context.cluster} {.contexts[?(@.name=="dev")].context.user}\')" = "dev dev-admin" ]')])

b.nt('새 컨텍스트 만들기', '같은 운영 클러스터·사용자로 네임스페이스만 달리 보는 일이 잦습니다. `/tmp/kc` 에 **`prod-pay`** 라는 컨텍스트를 새로 만드세요. 클러스터는 `prod`, 사용자는 `prod-reader`, 기본 네임스페이스는 `pay` 입니다. (현재 컨텍스트는 바꾸지 않습니다)',
     '없는 이름으로 컨텍스트 항목을 정하면 새로 만들어집니다. 클러스터·사용자·네임스페이스를 각각 옵션으로 줍니다.',
     "kubectl config --kubeconfig /tmp/kc set-context prod-pay --cluster prod --user prod-reader --namespace pay\nkubectl config --kubeconfig /tmp/kc get-contexts\n\n# 컨텍스트는 클러스터와 사용자와 네임스페이스를 묶은 이름표일 뿐이다. 클러스터·사용자 정보는 한 번만 적어 두고 여러 컨텍스트가 나눠 쓴다",
     S1, [chk('새 컨텍스트의 묶음이 맞다', '[ "$(' + K + ' view -o jsonpath=\'{.contexts[?(@.name=="prod-pay")].context.cluster} {.contexts[?(@.name=="prod-pay")].context.user} {.contexts[?(@.name=="prod-pay")].context.namespace}\')" = "prod prod-reader pay" ]'),
          chk('현재 컨텍스트는 그대로다', '[ "$(' + K + ' current-context)" = dev ]')])

b.nt('두 파일 합치기', '새로 받은 스테이징 클러스터 설정 `/tmp/kc2` 를 기존 `/tmp/kc` 와 합쳐, 컨텍스트 세 개(`dev`, `prod`, `stage`)가 모두 든 **하나의 파일** `/tmp/merged` 를 만드세요. 합친 파일은 혼자서도 쓸 수 있어야 하므로 **토큰 같은 값이 가려지지 않고 그대로** 들어가야 합니다. (두 원본 파일은 그대로)',
     '`KUBECONFIG` 환경 변수에 여러 파일을 `:` 로 이어 주면 kubectl 이 합쳐서 읽습니다. 설정을 보여 주는 명령은 기본으로 비밀 값을 가리므로, 그대로 담는 옵션이 필요합니다.',
     "KUBECONFIG=/tmp/kc:/tmp/kc2 kubectl config view --flatten > /tmp/merged\nkubectl config --kubeconfig /tmp/merged get-contexts\ngrep token /tmp/merged\n\n# --flatten 없이 view 하면 token 은 REDACTED, 인증서 데이터는 DATA+OMITTED 로 가려져 쓸 수 없는 파일이 된다. 같은 이름이 겹치면 앞에 적은 파일이 이긴다",
     S6, [chk('컨텍스트가 모두 들어 있다', '[ "$(kubectl config --kubeconfig /tmp/merged get-contexts -o name 2>/dev/null | sort | tr "\\n" " " | xargs)" = "dev prod stage" ]'),
          chk('비밀 값이 가려지지 않았다', 'grep -q "tok-stage-0003" /tmp/merged && grep -q "tok-dev-0001" /tmp/merged && ! grep -q "REDACTED" /tmp/merged'),
          chk('클러스터 세 개가 모두 들어 있다', '[ "$(kubectl config --kubeconfig /tmp/merged view --raw -o jsonpath=\'{.clusters[*].cluster.server}\' 2>/dev/null | tr " " "\\n" | sort | tr "\\n" " " | xargs)" = "https://192.0.2.10:6443 https://192.0.2.20:6443 https://192.0.2.30:6443" ]'),
          chk('원본 파일은 그대로다', '[ "$(' + K + ' get-contexts -o name | wc -l)" = 2 ] && [ "$(kubectl config --kubeconfig /tmp/kc2 get-contexts -o name)" = stage ]')])

b.nt('내 터미널은 어디에 붙어 있나', '이제 연습 파일이 아니라 **내 터미널의 실제 설정**을 읽습니다(고치지 않습니다). 지금 kubectl 이 쓰는 **기본 네임스페이스**를 `/tmp/my_ns.txt` 에 저장하세요. (이름만)',
     '`--kubeconfig` 없이 설정을 보되 현재 컨텍스트 부분만 남기고, jsonpath 로 네임스페이스를 꺼내세요.',
     "kubectl config current-context\nkubectl config view --minify -o jsonpath='{..namespace}' > /tmp/my_ns.txt\ncat /tmp/my_ns.txt\n\n# 이 실습 환경은 세션마다 자기 네임스페이스만 쓸 수 있는 사용자를 준다. 그래서 -n 없이 명령해도 내 네임스페이스로 간다",
     "rm -f /tmp/my_ns.txt; true", [chk('저장한 이름이 맞다', '[ -n "$NS" ] && [ "$(tr -d "[:space:]" < /tmp/my_ns.txt)" = "$NS" ] && [ "$(kubectl config view --minify -o jsonpath=\'{..namespace}\')" = "$NS" ]')])

b.choice('kubeconfig 를 고르는 순서', 'kubectl 이 kubeconfig 파일을 고르는 우선순위로 알맞은 것은?', '명령 줄에 직접 준 값과 환경 변수 중 어느 쪽이 더 구체적인 지시인지 생각해 보세요.',
         ['--kubeconfig 옵션 > KUBECONFIG 환경 변수 > ~/.kube/config', 'KUBECONFIG 환경 변수 > --kubeconfig 옵션 > ~/.kube/config', '~/.kube/config > KUBECONFIG 환경 변수 > --kubeconfig 옵션', '--kubeconfig 옵션 > ~/.kube/config > KUBECONFIG 환경 변수'], 0,
         '명령의 `--kubeconfig` 가 가장 우선이고, 없으면 `KUBECONFIG` 환경 변수(여러 파일을 `:` 로 이어 합침), 그것도 없으면 `~/.kube/config` 를 씁니다.')

b.choice('컨텍스트가 묶는 것', 'kubeconfig 의 컨텍스트(context) 하나가 묶는 것으로 알맞은 것은?', '5번 실습에서 새 컨텍스트를 만들 때 준 옵션들을 떠올려 보세요.',
         ['클러스터, 사용자, 기본 네임스페이스', '클러스터, 노드, 기본 Pod', '사용자, 비밀번호, 역할(Role)', '서버 주소, 인증서, 토큰 값'], 0,
         '컨텍스트는 이미 정의된 클러스터와 사용자의 이름, 그리고 기본 네임스페이스를 묶은 이름표입니다. 서버 주소·인증서는 클러스터 항목에, 토큰은 사용자 항목에 있습니다.')

b.choice('view 가 값을 가리는 이유', '`kubectl config view` 로 본 파일을 그대로 다른 PC 에 복사했더니 접속이 안 됩니다. 이유로 알맞은 것은?', '출력에 실제 값 대신 어떤 글자가 나왔는지 보세요.',
         ['비밀 값이 REDACTED·DATA+OMITTED 로 가려져 출력됐다', 'kubeconfig 파일은 만든 PC 에서만 쓰도록 잠겨 있다', 'view 출력은 YAML 이 아니라 표 형식이라 읽을 수 없다', '복사한 PC 의 kubectl 버전이 서버보다 높아서 막혔다'], 0,
         '`view` 는 화면에 비밀이 드러나지 않게 토큰은 REDACTED, 인증서 데이터는 DATA+OMITTED 로 가립니다. 옮길 파일을 만들 때는 `--flatten` 을 씁니다(`--raw` 는 값만 드러낼 뿐 인증서 파일 경로 참조를 내용으로 바꿔 넣지 않습니다).')

b.fill('컨텍스트 전환', '현재 컨텍스트를 `prod` 로 바꾸려 합니다. 빈칸을 채우세요.', '3번 실습에서 쓴 하위 명령입니다.',
       'kubectl config {0} prod', ['use-context', 'set-context', 'get-contexts', 'rename-context'], [0],
       '`use-context` 가 현재 컨텍스트를 바꿉니다. `set-context` 는 컨텍스트 항목을 만들거나 고치고, `get-contexts` 는 목록, `rename-context` 는 이름 바꾸기입니다.')

b.order('새 클러스터 접속 설정 만들기', '받은 정보(서버 주소, CA, 토큰)로 새 클러스터에 접속하는 설정을 kubeconfig 에 손으로 만들려 합니다. **클러스터 → 사용자 → 둘을 묶는 컨텍스트 → 전환** 흐름으로 올바른 순서로 놓으세요.', '컨텍스트는 이미 있는 클러스터와 사용자의 이름을 가리킵니다.',
        ['set-context 로 둘을 묶은 컨텍스트를 만든다', 'set-cluster 로 서버 주소와 CA 를 넣는다', 'use-context 로 그 컨텍스트로 바꾼다', 'set-credentials 로 사용자와 토큰을 넣는다'], [1, 3, 0, 2],
        '클러스터(`set-cluster`)와 사용자(`set-credentials`)를 먼저 넣고, 둘을 묶는 컨텍스트(`set-context`)를 만든 뒤 `use-context` 로 바꿉니다.')

if __name__ == '__main__':
    preview(b)
