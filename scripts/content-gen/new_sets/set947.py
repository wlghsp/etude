import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 947: k8s 단원 9 실습 "무엇을 지켜볼까". 763(HPA·PDB 운영) 뒤에 둔다.
# 근거: docs/research/k8s_books_2026-12-03.md 후보 11 (Kubernetes Best Practices 2판 3장의 RED·USE 와 "지표 API·오브젝트 상태 지표" 관점 참고, 문장은 새로 씀).
# 비교한 세트: 725·806·729(cgroup 의 nr_throttled·memory 한도 비율 — 자원 포화(USE)는 이미 있어 이 세트에서 뺐다), 750(top 으로 CPU 독차지 앱 찾기),
#   763(없는 지표 API 를 쓰는 HPA), 339·23(깨진 Pod 진단). RED·kube-state-metrics 는 0건, metrics.k8s.io 를 직접 읽는 실습도 0건.
# 새 각도: ① 서비스 로그에서 한 경로의 RED(요청 수·5xx 수·가장 느린 응답) 뽑기(404 는 오류로 세지 않는다)
#   ② kubectl top 이 읽는 지표 API(metrics.k8s.io)를 --raw 로 직접 읽기  ③ "원하는 수 > 가용 수" 로 경보 대상 Deployment 가리기(0 으로 줄인 Deployment 는 경보가 아니다).
# 운영 클러스터는 metrics-server 가 있다(review_763.md, 750 이 운영에서 통과). 이미지는 busybox:1.36 만 쓴다. Pod 는 terminationGracePeriodSeconds 1, CPU 요청 5m.

N = '-n "$NS"'
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
CLEAN = ("rm -f /tmp/*.txt /tmp/*.json; "
         "kubectl delete deploy,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")

def pod(name, cmd):
    return f"""cat <<'EOF' | kubectl apply {N} -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {{name: {name}}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sh, -c, '{cmd}']
EOF
kubectl wait --for=condition=Ready pod/{name} {N} --timeout=90s >/dev/null 2>&1"""

# 1: 시작하자마자 접속 로그 60줄을 찍는 앱. 내용은 실행마다 다르다
GEN = ('awk "BEGIN{srand(); split(\\"/pay /cart /home\\",p,\\" \\"); for(i=1;i<=60;i++){x=p[int(rand()*3)+1]; '
       's=200; r=rand(); if(r<0.2)s=503; else if(r<0.3)s=404; printf \\"path=%s status=%d ms=%d\\\\n\\",x,s,int(rand()*900)+20}}"; exec sleep 7200')
SHOP = CLEAN + "\n" + pod('shop', GEN) + "\nsleep 1"
RED = ("echo \"$l\" | awk '$1==\"path=/pay\" {c++; split($2,a,\"=\"); if (a[2]+0>=500) e++; split($3,b,\"=\"); if (b[2]+0>m) m=b[2]+0} "
       "END {print c+0, e+0, m+0}'")

# 2: 지표가 잡힐 때까지 최대 45초만 기다린다(metrics-server 는 몇십 초마다 모은다). 그래도 없으면 학습자가 직접 부를 때
#    "아직 없음" 오류를 보게 되고, 본문이 잠시 뒤 다시 부르라고 안내한다(터미널은 setup 실패를 화면에 보여 주지 않는다)
METER = (CLEAN + "\n" + pod('meter', 'exec sleep 7200') + "\n"
         "end=$(( $(date +%s) + 45 )); while [ $(( end - $(date +%s) )) -ge 6 ]; do "
         "kubectl get --raw \"/apis/metrics.k8s.io/v1beta1/namespaces/$NS/pods/meter\" --request-timeout=3s >/dev/null 2>&1 && break; sleep 3; done")
# 원본 모양 확인: 한 줄 JSON, PodMetrics, 이 네임스페이스의 meter, 컨테이너 main 의 usage.memory 를 꺼낸다
MEMRE = '"containers":\\[\\{"name":"main","usage":\\{"cpu":"[0-9]+n?","memory":"[0-9]+Ki"\\}\\}\\]\\}$'
SHAPE = ('[ "$(wc -l < /tmp/meter.json 2>/dev/null)" -le 1 ] || exit 1; f=$(cat /tmp/meter.json); '
         'case "$f" in \'{"kind":"PodMetrics",\'*) ;; *) exit 1;; esac; '
         'echo "$f" | grep -q "\\"metadata\\":{\\"name\\":\\"meter\\",\\"namespace\\":\\"$NS\\"" || exit 1; '
         'echo "$f" | grep -q \'"timestamp":"[^"]\' || exit 1; '
         'v=$(echo "$f" | grep -Eo \'' + MEMRE + '\' | grep -o \'"memory":"[0-9]*Ki"\' | cut -d\'"\' -f4); [ -n "$v" ] || exit 1; ')

# 3: Deployment 여섯 개에 역할을 실행마다 다르게 나눈다. 정상 셋, 0 으로 줄인 것 하나, 바로 죽는 것 하나, 준비가 안 되는 것 하나
FLEET = CLEAN + f"""
set -- $(printf 'api\\nweb\\ncart\\nworker\\nreport\\nbatch\\n' | awk 'BEGIN{{srand()}} {{print rand(), $0}}' | sort | cut -d' ' -f2)
for i in 1 2 3 4 5 6; do
  eval n=\\${{$i}}
  rep=1; cmd='exec sleep 7200'; probe='[cat, /etc/hostname]'
  case $i in 4) rep=0;; 5) cmd='echo starting; exit 1';; 6) probe='[cat, /tmp/never]';; esac
  cat <<EOF | kubectl apply {N} -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {{name: $n}}
spec:
  replicas: $rep
  selector: {{matchLabels: {{app: $n}}}}
  template:
    metadata: {{labels: {{app: $n}}}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        {RES}
        command: [sh, -c, '$cmd']
        readinessProbe: {{exec: {{command: $probe}}, periodSeconds: 2}}
EOF
done
for i in 1 2 3; do eval n=\\${{$i}}; kubectl rollout status deploy/$n {N} --timeout=90s >/dev/null 2>&1; done
sleep 2"""
TRUTH = ("kubectl get deploy " + N + " -o jsonpath='{range .items[*]}{.metadata.name} {.spec.replicas} {.status.availableReplicas}{\"\\n\"}{end}' 2>/dev/null"
         " | awk '$3+0 < $2+0 {print $1}' | sort")

b = SetBuilder(947, '무엇을 지켜볼까: 로그로 RED 뽑기, 지표 API 직접 읽기, 경보 대상 가리기',
               '모니터링은 "무엇을 볼지"부터 정해야 합니다. 요청을 받는 서비스는 RED(요청 수·오류·응답 시간), 자원은 USE(사용률·포화·오류), 쿠버네티스 오브젝트는 "원하는 상태와 실제 상태의 차이"를 봐요. 로그에서 RED 를 뽑고, `kubectl top` 이 읽는 지표 API 를 직접 읽고, 경보를 울려야 할 Deployment 만 가려냅니다.',
               'k8s', 'k8s', 9, 0, '📈',
               [{"title": "Resource metrics pipeline", "url": "https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/"},
                {"title": "kube-state-metrics", "url": "https://github.com/kubernetes/kube-state-metrics"},
                {"title": "Deployment status", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#deployment-status"}], 947)
b.use_case = '대시보드나 경보 규칙을 처음 만들 때 "어떤 숫자를 볼지" 정하고, 지표가 안 나올 때 지표 API 를 직접 확인할 때 써요.'

# 1
b.nt('로그에서 한 경로의 RED 뽑기',
     'Pod `shop` 은 요청마다 `path=/pay status=200 ms=134` 같은 줄을 로그로 찍었습니다. 경로 `/pay` 만 골라 RED 세 숫자를 `/tmp/red.txt` 에 `요청수 오류수 가장느린ms` 순서로 한 줄에 적으세요(예: `21 4 877`).\n\n'
     '오류는 서버 잘못인 **5xx 만** 셉니다. 404 는 손님이 없는 주소를 부른 것이라 이 서비스의 오류로 치지 않아요.',
     '`kubectl logs shop` 을 `awk` 로 넘겨 첫 칸이 `path=/pay` 인 줄만 셉니다. `split($2,a,"=")` 처럼 `=` 뒤의 숫자를 떼어 내세요.',
     "kubectl logs shop | head -5\n"
     "kubectl logs shop | awk '$1==\"path=/pay\" {c++; split($2,a,\"=\"); if (a[2]+0>=500) e++; split($3,b,\"=\"); if (b[2]+0>m) m=b[2]+0}\n"
     "  END {print c+0, e+0, m+0}' > /tmp/red.txt\n"
     "cat /tmp/red.txt\n\n"
     "# 실제 서비스에서는 \"가장 느린 값\" 대신 p95·p99 같은 백분위를 본다. 하나뿐인 아주 느린 요청보다 많은 사용자가 겪는 느림이 중요해서다",
     SHOP,
     [chk('한 줄에 숫자 셋을 적었다', '[ "$(wc -l < /tmp/red.txt 2>/dev/null)" -eq 1 ] && grep -Eqx \' *[0-9]+ +[0-9]+ +[0-9]+ *\' /tmp/red.txt'),
      chk('세 숫자가 로그와 맞다', 'l=$(kubectl logs shop ' + N + ' 2>/dev/null) && [ -n "$l" ] || exit 1; e=$(' + RED + '); [ -n "$e" ] && grep -Eqx \' *[0-9]+ +[0-9]+ +[0-9]+ *\' /tmp/red.txt && [ "$(awk \'{print $1+0, $2+0, $3+0}\' /tmp/red.txt)" = "$e" ]')])

# 2
b.nt('kubectl top 이 읽는 지표 API 직접 읽기',
     '`kubectl top` 은 metrics-server 가 모은 값을 지표 API(`metrics.k8s.io`)에서 읽어 보여 줍니다. 이 API 를 직접 불러 Pod `meter` 의 지표 원본(JSON)을 `/tmp/meter.json` 에 저장하고, 그 안에 든 컨테이너 메모리 값(`220Ki` 처럼 단위까지)을 `/tmp/mem.txt` 에 적으세요.\n\nPod 를 막 만든 직후에는 지표가 아직 모이지 않아 `NotFound` 가 날 수 있어요. 그때는 30초쯤 뒤에 다시 불러 보세요.',
     '`kubectl get --raw` 는 API 경로를 그대로 부릅니다. 경로는 `/apis/그룹/버전/namespaces/네임스페이스/리소스/이름` 모양이고, 그룹은 `metrics.k8s.io`, 버전은 `v1beta1`, 리소스는 `pods` 예요. 지금 네임스페이스는 `$NS` 에 들어 있습니다. 메모리 값은 `"memory":"…"` 부분이에요.',
     "kubectl get --raw \"/apis/metrics.k8s.io/v1beta1/namespaces/$NS/pods/meter\" > /tmp/meter.json\n"
     "cat /tmp/meter.json; echo\n"
     "grep -o '\"memory\": *\"[^\"]*\"' /tmp/meter.json | head -1 | sed 's/.*\"\\([^\"]*\\)\"$/\\1/' > /tmp/mem.txt\n"
     "cat /tmp/mem.txt\n"
     "kubectl top pod meter   # 같은 값을 사람이 읽기 좋게 바꿔 보여 준다\n\n"
     "# top 이 \"Metrics API not available\" 라고 하면 이 경로가 응답하는지부터 본다. HPA 도 같은 API 를 읽는다",
     METER,
     [chk('지표 원본을 저장했다', SHAPE + 'true'),
      chk('적은 메모리 값이 원본과 같다', SHAPE + '[ "$(tr -d \' \\n\' < /tmp/mem.txt 2>/dev/null)" = "$v" ] || exit 1; '
          # 지금 값과 크게 다르면 실패. 메모리는 조금씩 바뀌므로 절반~두 배 안이면 받는다
          'n=$(kubectl get --raw "/apis/metrics.k8s.io/v1beta1/namespaces/$NS/pods/meter" --request-timeout=5s 2>/dev/null | grep -Eo \'' + MEMRE + '\' | grep -o \'"memory":"[0-9]*Ki"\' | tr -dc 0-9); w=$(echo "$v" | tr -dc 0-9); '
          '[ -n "$n" ] && [ -n "$w" ] && [ $((w * 2)) -ge "$n" ] && [ $((n * 2)) -ge "$w" ]')])

# 3
b.nt('경보를 울려야 할 Deployment 만 가려내기',
     '이 네임스페이스의 Deployment 여섯 개 가운데 "원하는 복제본 수보다 실제로 쓸 수 있는(available) 복제본이 적은" 것만 골라, 이름을 `/tmp/alert.txt` 에 한 줄에 하나씩 적으세요. 순서는 상관없습니다.\n\n'
     '일부러 0 으로 줄여 둔 Deployment 는 원하는 수와 실제 수가 같으니 경보 대상이 아니에요.',
     '`kubectl get deploy` 의 `READY` 열은 `준비된/원하는` 수이고, 경보에 쓸 수는 `AVAILABLE` 열(준비된 뒤 `minReadySeconds` 만큼 버틴 수)입니다. 스크립트로 하려면 `-o jsonpath` 로 `.spec.replicas` 와 `.status.availableReplicas` 를 뽑아 비교하세요. 가용이 0 이면 그 필드가 아예 비어 있어요.',
     "kubectl get deploy\n"
     "kubectl get deploy -o jsonpath='{range .items[*]}{.metadata.name} {.spec.replicas} {.status.availableReplicas}{\"\\n\"}{end}' \\\n"
     "  | awk '$3+0 < $2+0 {print $1}' > /tmp/alert.txt\n"
     "cat /tmp/alert.txt\n\n"
     "# kube-state-metrics 는 이 두 값을 kube_deployment_spec_replicas, kube_deployment_status_replicas_available 지표로 내보낸다.\n"
     "# 경보 규칙도 \"앞이 뒤보다 큰 상태가 몇 분 넘게 이어지면\" 으로 쓴다. 롤아웃 중 잠깐 생기는 차이까지 울리지 않게 하려는 것이다",
     FLEET,
     [chk('이름을 적었다', '[ -s /tmp/alert.txt ]'),
      chk('경보 대상과 정확히 같다', 'e=$(' + TRUTH + '); [ -n "$e" ] && [ "$(grep -v \'^ *$\' /tmp/alert.txt | tr -d \' \' | sort)" = "$e" ]')])

b.choice('어떤 신호부터 볼까',
         '결제 API 서버의 대시보드를 처음 만듭니다. 이 서비스가 사용자에게 제대로 일하고 있는지 보려면 먼저 어떤 세 숫자를 둘까요?',
         '1번에서 뽑은 세 숫자를 떠올려 보세요.',
         ["초당 요청 수, 실패한(5xx) 요청 비율, 응답 시간(백분위)", "CPU 사용률, 메모리 사용률, 디스크 사용률(노드와 Pod 단위 평균)", "실행 중인 Pod 수, Ready 상태인 노드 수, 재시작한 컨테이너 수", "하루 배포 횟수, 머지된 커밋 수, 배포한 이미지 크기"], 0,
         '요청을 받는 서비스는 RED(Rate·Errors·Duration)로 사용자가 겪는 상태를 먼저 봅니다. CPU·메모리 같은 자원 숫자는 USE(Utilization·Saturation·Errors)로 원인을 좁힐 때 보는 쪽이에요. 자원이 한가해도 사용자는 오류를 겪을 수 있습니다.')

b.choice('metrics-server 와 kube-state-metrics',
         '"Deployment 의 원하는 복제본 수와 가용 복제본 수" 를 지표로 모아 경보를 걸고 싶습니다. 어디서 오는 지표를 써야 할까요?',
         '하나는 Pod 가 지금 쓰는 CPU·메모리, 다른 하나는 API 오브젝트의 상태를 지표로 바꿉니다.',
         ["kube-state-metrics: API 오브젝트의 spec·status 를 지표로 내보낸다", "metrics-server: kubelet 에서 CPU·메모리 사용량을 모아 HPA 와 kubectl top 에 준다", "kubectl top: 실행할 때마다 Pod 사용량을 보여 주고 결과를 파일로 남겨 둔다", "컨테이너 로그: 앱이 시작할 때 현재 복제본 수를 줄마다 찍어 남긴다"], 0,
         'metrics-server 는 지금 쓰는 CPU·메모리만 잠깐 들고 있어 `kubectl top` 과 HPA 가 씁니다(기록을 남기지 않아요). 복제본 수, 재시작 횟수, Job 성공 여부처럼 오브젝트의 상태는 kube-state-metrics 가 지표로 바꿔 Prometheus 같은 수집기가 모읍니다.')

b.fill('지표 API 경로', 'Pod 의 CPU·메모리 사용량을 담은 지표 API 를 직접 부르는 명령입니다. 빈칸을 채우세요.', '`kubectl top` 이 내부에서 부르는 API 그룹이에요.',
       'kubectl get --raw "/apis/{0}/v1beta1/namespaces/$NS/pods"', ['metrics.k8s.io', 'apps', 'monitoring.coreos.com', 'custom.metrics.k8s.io'], [0],
       '`metrics.k8s.io` 는 metrics-server 가 제공하는 자원 지표 API 입니다. `custom.metrics.k8s.io` 는 Prometheus 어댑터 같은 것이 따로 있어야 생기는 사용자 지표 API 예요(763 에서 없는 지표 API 를 쓰는 HPA 를 봤습니다).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''kubectl logs shop | head -5

# 요청 수: /pay 줄을 센다 (뒤의 빈칸까지 넣어 다른 경로가 섞이지 않게 한다)
kubectl logs shop | grep -c 'path=/pay '

# 오류 수: 그중 상태 코드가 5 로 시작하는 줄만 센다
kubectl logs shop | grep 'path=/pay ' | grep -c 'status=5'

# 가장 느린 ms: = 로 나눈 넷째 칸(ms 값)으로 정렬해 마지막 줄을 본다
kubectl logs shop | grep 'path=/pay ' | sort -t= -k4 -n | tail -1

echo "21 4 877" > /tmp/red.txt

# 실제 서비스에서는 "가장 느린 값" 대신 p95·p99 같은 백분위를 본다. 하나뿐인 아주 느린 요청보다 많은 사용자가 겪는 느림이 중요해서다''',
})

if __name__ == '__main__':
    preview(b)
