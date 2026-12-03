import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 941: k8s 단원 63 쉬운 실습. 퀴즈 205·308(네임스페이스·조회·권한 기본: -n·-A, get all, -o name, -w, --sort-by, auth can-i, annotate, scale 0) 바로 뒤에 둔다.
# 근거: docs/research/k8s_books_2026-12-03.md 후보 2 (KiA2 10장 네임스페이스·라벨, KBP 2장 공유 클러스터의 네임스페이스 관점 참고, 문장은 새로 씀).
# 학습자는 자기 네임스페이스의 edit 와 노드·네임스페이스 읽기만 있다(backend/src/verify/permission-probes.ts). 네임스페이스 만들기·-A 조회는 할 수 없어 과제로 넣지 않았다.
# 비교한 세트: 492(auth can-i 한 문제, 심화), 671(내 권한 표, 심화), 805(Forbidden 으로 요청서, 심화), 881:3(--sort-by restartCount), 500(-o name 한 문제),
#   20·345(scale), 824(손풀기). 겹침(받아들임): 입문이라 쓰는 명령은 겹치지만 질문의 각도를 바꿨다.
# 새 각도: 내 권한 세 가지를 auth can-i 로 직접 묻고 적기(쿼터는 못 지운다는 것까지), -o name 으로 종류/이름 목록 저장, 만든 시각으로 가장 새 Pod 찾기,
#   replicas 0 으로 내려 Deployment 는 남기고 Pod 만 없애기.
# 허점(받아들임): 1번 답은 yes/no 세 줄이라 추측으로 1/8. 입문 과제라 더 막지 않는다.
# 이미지는 quest-images.txt 의 busybox:1.36 만 쓴다. 모든 Pod 는 terminationGracePeriodSeconds 1, CPU 요청 5m.

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt; "
         "kubectl delete deploy,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
RAND = "$(head -c 2 /dev/urandom | od -An -tx1 | tr -d ' \\n')"

def deploy(name, replicas=1):
    return f"""cat <<EOF | kubectl apply {N} -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {{name: {name}}}
spec:
  replicas: {replicas}
  selector: {{matchLabels: {{app: {name}}}}}
  template:
    metadata: {{labels: {{app: {name}}}}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        {RES}
        command: [sleep, '7200']
EOF"""

def pod(name):
    return f"""cat <<EOF | kubectl apply {N} -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {{name: {name}}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sleep, '7200']
EOF"""

CAN = lambda verb, res: f'kubectl auth can-i {verb} {res} {N} 2>/dev/null'
EXPECT_CAN = '"$(' + CAN('delete', 'pods') + ')" "$(' + CAN('delete', 'resourcequotas') + ')" "$(' + CAN('list', 'nodes') + ')"'

# 2: 이름이 무작위인 Deployment 셋과 Pod 하나. 이름은 metadata·selector·라벨 세 곳에 들어가므로 셸 변수로 한 번만 뽑는다(점검 차단 1)
DEPLOYS = (CLEAN + "\n" + "".join(f"{v}={RAND}\n" for v in ('a1', 'a2', 'a3'))
           + "\n".join(deploy(f'{p}-${v}') for p, v in (('api', 'a1'), ('web', 'a2'), ('batch', 'a3'))) + "\n" + pod('lonely'))
DEPNAMES = "kubectl get deploy " + N + " -o name | sort"

# 3: 2초 간격으로 만든, 이름이 무작위인 Pod 셋
PODS3 = CLEAN + "\n" + f"\nsleep 2\n".join(pod(f'job-{RAND}') for _ in range(3))
NEWEST = "kubectl get pods " + N + " --sort-by=.metadata.creationTimestamp -o name | tail -1 | sed 's#^pod/##'"

# 4: 복제본 둘인 Deployment
WEB = CLEAN + "\n" + deploy('web', 2) + "\nkubectl rollout status deploy/web " + N + " --timeout=90s >/dev/null 2>&1"

b = SetBuilder(941, '네임스페이스 안에서 조회와 권한 손연습: auth can-i, -o name, 가장 새 Pod, replicas 0',
               '앞 퀴즈에서 읽은 조회·권한 명령을 내 네임스페이스에서 직접 써 봅니다. 내가 할 수 있는 일을 `auth can-i` 로 묻고, `-o name` 으로 목록을 저장하고, 만든 시각으로 가장 새 Pod 를 찾고, Deployment 를 지우지 않고 Pod 만 모두 내립니다. 한 문제에 한 가지씩이에요.',
               'k8s', 'k8s', 63, 0, '🔎',
               [{"title": "네임스페이스", "url": "https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/"},
                {"title": "kubectl auth can-i", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_auth/kubectl_auth_can-i/"},
                {"title": "kubectl 치트 시트", "url": "https://kubernetes.io/docs/reference/kubectl/quick-reference/"}], 941)
b.use_case = '공유 클러스터에서 내 권한이 어디까지인지 먼저 확인하거나, 점검 동안 앱을 지우지 않고 잠시 내릴 때 써요.'

# 1
b.nt('내 권한 세 가지 물어보기',
     '`kubectl auth can-i` 로 아래 세 가지를 지금 계정으로 할 수 있는지 물어보고, 나온 답(`yes` 또는 `no`)을 순서대로 한 줄에 하나씩 `/tmp/can.txt` 에 적으세요.\n\n1. 내 네임스페이스의 Pod 지우기\n2. 내 네임스페이스의 ResourceQuota(쿼터) 지우기\n3. 노드 목록 보기',
     '`kubectl auth can-i 동사 리소스` 모양입니다. 동사는 `delete`, `list` 를, 리소스는 `pods`, `resourcequotas`, `nodes` 를 씁니다. 답만 한 줄로 나오므로 `>>` 로 이어 붙이면 됩니다.',
     "kubectl auth can-i delete pods > /tmp/can.txt\n"
     "kubectl auth can-i delete resourcequotas >> /tmp/can.txt\n"
     "kubectl auth can-i list nodes >> /tmp/can.txt\n\n"
     "# 학습 계정은 자기 네임스페이스를 고칠 수 있지만, 자원 상한(쿼터)은 관리자만 바꾼다. 노드는 읽기만 열려 있다. 실제로 해 보기 전에 묻는 습관이 공유 클러스터에서 안전하다",
     CLEAN,
     [chk('세 줄을 적었다', '[ "$(grep -c . /tmp/can.txt 2>/dev/null)" = 3 ]'),
      chk('실제 권한과 같다', 'set -- ' + EXPECT_CAN + '; [ -n "$1" ] && [ "$(tr -d " \\r" < /tmp/can.txt | grep . | tr "\\n" " " | xargs)" = "$1 $2 $3" ]')])

# 2
b.nt('Deployment 목록을 종류/이름으로 저장하기',
     '내 네임스페이스의 Deployment 목록을 `deployment.apps/이름` 모양으로 한 줄에 하나씩 `/tmp/deploys.txt` 에 저장하세요. Deployment 이름에는 실행마다 다른 글자가 붙어 있고, Deployment 가 아닌 Pod 도 하나 섞여 있습니다.',
     '`kubectl get` 의 출력 형식 `-o name` 은 머리줄 없이 `종류/이름` 만 찍습니다. 다른 명령에 그대로 넘기기 좋은 모양이에요.',
     "kubectl get deployments -o name > /tmp/deploys.txt\n"
     "cat /tmp/deploys.txt\n\n"
     "# -o name 의 결과는 kubectl delete, kubectl rollout restart 처럼 이름을 받는 명령에 그대로 넘길 수 있다",
     DEPLOYS,
     [chk('목록을 저장했다', '[ -s /tmp/deploys.txt ]'),
      chk('Deployment 목록과 같다', 'e=$(' + DEPNAMES + '); a=$(tr -d " \\r" < /tmp/deploys.txt | grep . | sort); [ -n "$e" ] && [ "$a" = "$e" ]')])

# 3
b.nt('가장 나중에 만든 Pod 찾기',
     '가장 **나중에 만들어진** Pod 의 이름을 `/tmp/newest.txt` 에 적으세요. Pod 셋은 2초 간격으로 만들어졌고 이름은 무작위입니다.',
     '`kubectl get pods --sort-by=` 에 만든 시각 필드(`.metadata.creationTimestamp`)를 주면 오래된 것부터 정렬됩니다. 마지막 줄이 가장 새 Pod 예요.',
     "kubectl get pods --sort-by=.metadata.creationTimestamp\n"
     "kubectl get pods --sort-by=.metadata.creationTimestamp -o name | tail -1 | sed 's#^pod/##' > /tmp/newest.txt\n\n"
     "# AGE 열은 반올림한 값이라 몇 초 차이는 눈으로 가리기 어렵다. 만든 시각으로 정렬하면 정확하다",
     PODS3,
     [chk('이름을 적었다', '[ -s /tmp/newest.txt ]'),
      chk('가장 새 Pod 와 같다', 'e=$(' + NEWEST + ' 2>/dev/null); a=$(sed "s#^pod/##" /tmp/newest.txt | tr -d "[:space:]"); [ -n "$e" ] && [ "$a" = "$e" ]')])

# 4
b.nt('Deployment 는 남기고 Pod 만 모두 내리기',
     'Deployment `web` 을 **지우지 않고** Pod 가 하나도 없게 내리세요. 점검이 끝나면 다시 올릴 수 있도록 Deployment 와 설정은 그대로 둡니다.',
     '`kubectl scale` 로 복제본 수를 0 으로 정합니다. 다시 올릴 때는 같은 명령에 원래 수를 주면 됩니다.',
     "kubectl scale deployment web --replicas=0\n"
     "kubectl get deployment web\n"
     "kubectl get pods -l app=web\n\n"
     "# Pod 를 직접 지우면 Deployment 가 곧 새로 만든다. 개수를 0 으로 정해야 내려간 채로 있다",
     WEB,
     [chk('Deployment 가 남아 있다', 'kubectl get deployment web ' + N + ' >/dev/null 2>&1'),
      chk('복제본 수를 바꿨다', '[ "$(kubectl get deployment web ' + N + ' -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = 0 ]'),
      chk('web 의 Pod 가 없다', 'kubectl wait --for=delete pod -l app=web ' + N + ' --timeout=10s >/dev/null 2>&1; [ -z "$(kubectl get pods -l app=web ' + N + ' -o name 2>/dev/null)" ]')])

b.choice('쿼터를 지울 수 없는 이유',
         '1번에서 학습 계정은 내 네임스페이스의 Pod 는 지울 수 있지만 ResourceQuota 는 지울 수 없었습니다. 공유 클러스터에서 이렇게 나누는 까닭으로 **알맞은** 것은?',
         '쿼터가 무엇을 막으려고 있는지 떠올려 보세요.',
         ['쿼터를 사용자가 풀면 한 사람이 클러스터 자원을 다 쓸 수 있어서', '쿼터는 클러스터 범위 리소스라 네임스페이스 권한이 닿지 않아서', 'ResourceQuota 는 만든 뒤에는 누구도 지울 수 없어서', 'Pod 가 있는 동안에는 쿼터를 지울 수 없어서'], 0,
         'ResourceQuota 는 네임스페이스 안의 리소스지만, 네임스페이스를 쓰는 사람이 스스로 풀 수 있으면 상한의 의미가 없습니다. 그래서 관리자가 정하고 사용자에게는 고치는 권한을 주지 않습니다. 관리자는 지울 수 있고, Pod 가 있어도 지울 수 있습니다.')

b.fill('내 권한 한꺼번에 보기', '지금 네임스페이스에서 내가 할 수 있는 동작을 **표로 한꺼번에** 보는 명령입니다. 빈칸을 채우세요.', '"목록" 이라는 뜻의 영어 단어예요.',
       "kubectl auth can-i {0}", ['--list', '--all', '-A', '--show'], [0],
       '`kubectl auth can-i --list` 는 리소스별로 허용된 동사를 표로 보여 줍니다. 하나씩 묻기 전에 전체 모양을 볼 때 씁니다. `-A` 는 모든 네임스페이스를 뜻하는 다른 옵션입니다.')

if __name__ == '__main__':
    preview(b)
