import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1430: k8s 단원 64(컨테이너 실행·재시작·Deployment 읽기) 쉬운 실습 — Deployment 의 흔적 읽기. 실습 5개(퀴즈 없음).
# 퀴즈 312(Deployment 와 ReplicaSet 2/2) 뒤에 둔다(최종 순서는 리드가 정한다).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(/tmp/fill/brief.md, k8s_add.md, 배정 1429·1430).
# 비교한 세트: 단원 64 전부(퀴즈 208·309·211·310·214·311·217·312·220·313, 실습 629·942·756·483·496·339·654·672·493·695·713·808)와
#   k8s 분야 터미널 제목·본문 전체(regexp 조회). 특히 157:2(Recreate 의 ScalingReplicaSet, 선택형), 345·683(maxSurge 세기), 484:4·713:3·500:9·236:10(set env 로 넣기·지우기·--from),
#   1104:1(spec 의 env 를 exec 로 읽기), 224:12(이미지별 개수, 순서형), 750·791(쓰는 Deployment 고르기), 20:3·37:1·1104:4(Pod IP 확인), 483(ownerReferences), 492:3·948:3(주인 없는 Pod),
#   666(라벨 떼어 빼기), 712(0 으로 내렸다 되돌리기).
#   같은 회차 형제 파일도 대조했다: 1433:3(restartedAt 으로 누가 재시작했나)·1431:4(혼자 다른 이미지로 도는 Pod) 와 겹쳐 처음 초안의 두 문제를 뺐다.
#   1426:5(지워진 Pod 이름을 이벤트에서) 는 Pod 이벤트, 여기 1번은 Deployment 의 ScalingReplicaSet 이벤트다.
# 겹치지 않게 고른 것(regexp 조회, 2026-12-22):
#   1 Deployment 의 replicas 가 바뀐 이력을 ScalingReplicaSet 이벤트로 읽기 — 터미널 0건. 같은 이름의 옛 Deployment 이벤트를 uid 로 가른다.
#   2 Pod 가 0개라 exec 를 못 하는 Deployment 의 컨테이너별 환경 변수 읽기(set env --list -c) — '--list' 0건.
#   3 init·사이드카 컨테이너까지 포함해 특정 이미지를 쓰는 Deployment 모두 찾기 — 'initContainers[*].image' 0건.
#   4 로그에 찍힌 IP 로 Pod 와 그 주인 Deployment 찾기 — Pod IP 문제는 확인·접속뿐, 거꾸로 주인을 찾는 것은 0건.
#   5 pod-deletion-cost 로 줄일 때 남길 Pod 정하기 — 'deletion-cost' 0건. setup 이 일하지 않는 두 Pod 에 비용 100 을 달아 두어, 그냥 줄이면 늘 일하는 Pod(비용 0)가 먼저 지워진다.
# 이미지는 busybox:1.36·1.37, nginx:1.27-alpine(quest-images.txt). 3번은 Pod 0개라 이미지를 받지 않는다. 모든 Pod 는 terminationGracePeriodSeconds 1, 작은 requests·limits(쿼터 pods=12).
# 기대값은 setup 이 실행마다 무작위로 정하고 /var/tmp/.lab1430_* 에 남긴다. 학습자가 고칠 수 있는 /tmp 나 오브젝트에서 기대값을 뽑지 않는다.
# 이벤트는 클러스터 기본 보존 시간(보통 1시간)이 지나면 사라진다(1번).

K = 'kubectl -n "$NS"'
def kk(s): return s.replace('@K', K)

CLEAN = kk(r"""rm -f /tmp/*.txt /tmp/*.log /var/tmp/.lab1430_*
@K delete deploy --all --ignore-not-found --wait=false >/dev/null 2>&1
for i in $(seq 1 60); do @K delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; [ -z "$(@K get pod -o name 2>/dev/null)" ] && break; sleep 1; done
""")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
RND = '$(od -An -N2 -tu2 /dev/urandom | tr -d " ")'

def DEP(name, replicas):
    return f"""apiVersion: apps/v1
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
        command: [sleep, "7200"]
        {RES}
---
"""

def same_file(f, h):
    return f'[ -s {f} ] && [ "$(grep -c . {f})" = "$(grep -c . {h})" ] && [ "$(tr -d " \\r" < {f} | grep .)" = "$(grep . {h})" ]'

b = SetBuilder(1430, 'k8s Deployment 읽기 손연습: replicas 가 바뀐 이력, Pod 없는 Deployment 의 환경 변수, init·사이드카까지 이미지 찾기, IP 로 주인 찾기, 줄일 때 일하는 Pod 남기기',
               'Deployment 를 고치기 전에 스펙과 지나온 흔적을 읽는 연습입니다. replicas 를 늘리고 줄인 이벤트, Pod 가 없을 때의 환경 변수, init·사이드카 컨테이너까지 포함한 이미지, 로그에 찍힌 IP 의 주인을 찾고, 마지막으로 Pod 수를 줄일 때 일하는 Pod 를 남겨 봅니다.',
               'k8s', 'k8s', 64, 162, '🔧',
               [{"title": "Deployment", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"},
                {"title": "ReplicaSet: Pod 삭제 비용", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/#pod-deletion-cost"},
                {"title": "kubectl set env", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_set/kubectl_set_env/"},
                {"title": "kubectl get events", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_events/"}], 1430)
b.use_case = '보안 공지·장애 대응에서 "어느 Deployment 가 이 이미지를 쓰나, 누가 언제 Pod 수를 바꿨나, 이 IP 는 누구 것인가"를 확인하고, 줄일 때 일하는 Pod 를 지킬 때 써요.'

# 1 replicas 가 바뀐 이력. 1→A(4~6), A→B(1~2), B→C(2~3, B 와 다름): 세 전환이 늘 서로 달라 같은 메시지로 합쳐지는(count 2) 이벤트가 없다
EVN = kk("@K get events --field-selector involvedObject.uid=$U,reason=ScalingReplicaSet -o name 2>/dev/null | wc -l")
S2 = CLEAN + kk("""A=$(( """ + RND + """ % 3 + 4 )); B=$(( """ + RND + """ % 2 + 1 )); C=$(( """ + RND + """ % 2 + 2 )); [ "$C" = "$B" ] && C=3
@K delete events --field-selector involvedObject.name=report >/dev/null 2>&1
cat <<'EOF' | @K apply -f - >/dev/null
""" + DEP('report', 1) + """EOF
U=$(@K get deploy report -o jsonpath='{.metadata.uid}')
ev() { for i in $(seq 1 30); do [ "$(""" + EVN + """)" -ge "$1" ] && break; sleep 1; done; sleep 1; }
ev 1; @K scale deploy/report --replicas=$A >/dev/null; ev 2
@K scale deploy/report --replicas=$B >/dev/null; ev 3
@K scale deploy/report --replicas=$C >/dev/null; ev 4
printf '1\\n%s\\n%s\\n%s\\n' $A $B $C > /var/tmp/.lab1430_h
@K rollout status deploy/report --timeout=90s >/dev/null 2>&1
true""")
b.nt('Deployment 의 Pod 수가 바뀐 이력 읽기',
     'Deployment `report` 는 1개로 만들어진 뒤 누군가 몇 번 `kubectl scale` 로 늘리고 줄였습니다. 부하 시험을 언제 얼마나 했는지 알아보려 합니다. Pod 수(replicas)가 바뀐 순서대로 `/tmp/history.txt` 에 **한 줄에 숫자 하나씩** 적으세요. 처음 만들었을 때의 `1` 부터 지금 수까지입니다.\n\n예: 1개로 만들고 → 6 → 2 로 바꿨다면\n```\n1\n6\n2\n```',
     '지금 값만 보이는 `spec` 에는 이력이 없습니다. Deployment 컨트롤러는 ReplicaSet 의 수를 바꿀 때마다 Deployment 에 **이벤트**를 남깁니다. `kubectl describe deploy report` 의 맨 아래나 `kubectl get events` 에서 `from X to Y` 를 찾아 시간 순서대로 읽어 보세요.',
     "kubectl describe deploy report | sed -n '/^Events:/,$p'\n"
     "kubectl get events --field-selector involvedObject.name=report --sort-by=.lastTimestamp -o custom-columns=TIME:.lastTimestamp,MSG:.message\n"
     "U=$(kubectl get deploy report -o jsonpath='{.metadata.uid}')   # 같은 이름으로 지웠다 만든 옛 Deployment 의 이벤트는 빼고\n"
     "kubectl get events --field-selector involvedObject.uid=$U,reason=ScalingReplicaSet --sort-by=.lastTimestamp -o jsonpath='{range .items[*]}{.message}{\"\\n\"}{end}' | awk '{print $NF}' > /tmp/history.txt\n"
     "cat /tmp/history.txt\n\n"
     "# 'Scaled up replica set report-xxxx from 1 to 4' 처럼 ReplicaSet 을 몇에서 몇으로 바꿨는지가 남는다. 이벤트는 클러스터가 정한 시간(보통 1시간)이 지나면 지워지므로 오래된 이력은 모니터링·감사 로그에서 찾는다",
     S2,
     [chk('숫자를 적었다', '[ -s /tmp/history.txt ]'),
      chk('바뀐 순서와 수가 맞다', same_file('/tmp/history.txt', '/var/tmp/.lab1430_h'))])

# 2 Pod 가 없는 Deployment 의 환경 변수
S3 = CLEAN + kk(r"""X=$(( """ + RND + r""" % 9000 + 1000 )); Y=$(( """ + RND + r""" % 9000 + 1000 ))
[ "$X" = "$Y" ] && Y=$((Y+1))
cat <<EOF | @K apply -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: nightly}
spec:
  replicas: 0
  selector: {matchLabels: {app: nightly}}
  template:
    metadata: {labels: {app: nightly}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: [sleep, "7200"]
        env: [{name: BUCKET, value: "stage-$X"}, {name: REGION, value: kr-1}]
        """ + RES + r"""
      - name: uploader
        image: busybox:1.36
        command: [sleep, "7200"]
        env: [{name: REGION, value: kr-1}, {name: BUCKET, value: "backup-$Y"}, {name: RETRY, value: "3"}]
        """ + RES + r"""
EOF
echo "backup-$Y" > /var/tmp/.lab1430_b
true""")
b.nt('Pod 가 없는 Deployment 의 컨테이너 환경 변수 읽기',
     'Deployment `nightly` 는 밤에만 늘려서 돌리는 일괄 작업이라 지금은 Pod 가 **0개**입니다. 그래서 `kubectl exec` 로 들어가 볼 수가 없습니다. 이 Deployment 에는 컨테이너가 `app` 과 `uploader` 둘 있는데, 둘 다 `BUCKET` 이라는 환경 변수를 서로 다른 값으로 씁니다.\n\n**`uploader` 컨테이너**의 `BUCKET` 값을 `/tmp/bucket.txt` 에 값만 저장하세요.',
     '환경 변수를 바꿀 때 쓰는 `kubectl set env` 에는 바꾸지 않고 **목록만 보여 주는** 옵션이 있습니다(`kubectl set env --help` 에서 `list`). 컨테이너를 하나만 고르는 옵션도 함께 쓰세요. `-o yaml` 로 봐도 됩니다. 어느 컨테이너의 `env` 인지 헷갈리지만 않으면 돼요.',
     "kubectl get deploy nightly\n"
     "kubectl set env deploy/nightly --list\n"
     "kubectl set env deploy/nightly --list -c uploader\n"
     "kubectl set env deploy/nightly --list -c uploader | sed -n 's/^BUCKET=//p' > /tmp/bucket.txt\n"
     "cat /tmp/bucket.txt\n\n"
     "# --list 는 Deployment 의 Pod 템플릿에 적힌 env 를 '# Deployment nightly, container uploader' 머리줄과 함께 보여 준다. Pod 가 없어도 되고, ConfigMap·Secret 에서 오는 값은 출처만 주석으로 적는다",
     S3,
     [chk('값을 저장했다', '[ -s /tmp/bucket.txt ]'),
      chk('uploader 컨테이너의 값이다', '[ "$(tr -d " \\r\\n" < /tmp/bucket.txt)" = "$(cat /var/tmp/.lab1430_b)" ]')])

# 3 취약 이미지를 쓰는 Deployment 모두 찾기
def TPL(name, v):
    c = lambda n, img: f"      - name: {n}\n        image: {img}\n        command: [sleep, \"7200\"]\n        {RES}\n"
    init = f"      initContainers:\n      - name: migrate\n        image: busybox:1.36\n        command: [sh, -c, 'echo migrate']\n        {RES}\n"
    body = {'A': c('main', 'busybox:1.37'),
            'B': c('main', 'busybox:1.36'),
            'C': c('main', 'nginx:1.27-alpine') + c('log-shipper', 'busybox:1.36'),
            'D': c('main', 'busybox:1.37'),
            'E': c('main', 'nginx:1.27-alpine') + c('log-shipper', 'busybox:1.37')}[v]
    return (f"apiVersion: apps/v1\nkind: Deployment\nmetadata: {{name: {name}}}\nspec:\n  replicas: 0\n  selector: {{matchLabels: {{app: {name}}}}}\n"
            f"  template:\n    metadata: {{labels: {{app: {name}}}}}\n    spec:\n      terminationGracePeriodSeconds: 1\n"
            + (init if v == 'D' else '') + "      containers:\n" + body + "---\n")

# 이름 여섯에 틀 A~E 를 실행마다 섞어 붙인다(C 사이드카·D init 은 늘 하나 이상)
S3I = CLEAN + kk("""V=$(printf '%s\\n' A B C D E D | awk -v s=""" + RND + """ 'BEGIN{srand(s)} {print rand() " " $0}' | sort -n | cut -d' ' -f2 | tr -d '\\n')
i=0; : > /var/tmp/.lab1430_v
for n in web api auth report batch audit; do i=$((i+1)); v=$(echo $V | cut -c$i)
  case $v in
""" + ''.join(f"    {v}) cat <<'EOF' | sed \"s/__N__/$n/g\" | @K apply -f - >/dev/null\n{TPL('__N__', v)}EOF\n    ;;\n" for v in 'ABCDE') + """  esac
  case $v in B|C|D) echo $n >> /var/tmp/.lab1430_v;; esac
done
sort -o /var/tmp/.lab1430_v /var/tmp/.lab1430_v
true""")
b.nt('보안 공지가 난 이미지를 쓰는 Deployment 모두 찾기',
     '보안 공지가 나서 이미지 **`busybox:1.36`** 을 쓰는 곳을 모두 바꿔야 합니다. 이 네임스페이스의 Deployment 는 점검 때문에 모두 Pod 0개로 내려 두어서, 떠 있는 Pod 로는 찾을 수 없습니다. Deployment 스펙을 읽어 `busybox:1.36` 을 **어디에든** 쓰는 Deployment 이름을 `/tmp/vuln.txt` 에 한 줄에 하나씩 적으세요(순서는 상관없음).\n\n앱 컨테이너만 보면 놓칩니다. 컨테이너가 둘인 Deployment 도 있고, 앱보다 먼저 한 번 도는 init 컨테이너에 쓴 Deployment 도 있습니다.',
     'Pod 템플릿에는 `spec.template.spec.containers` 말고 `spec.template.spec.initContainers` 목록도 있습니다. `-o jsonpath` 에서 `{range .items[*]}...{end}` 로 Deployment 마다 한 줄을 만들고, 목록 전체의 이미지는 `[*].image` 로 꺼낼 수 있어요.',
     "kubectl get deploy\n"
     "kubectl get deploy -o jsonpath='{range .items[*]}{.metadata.name}: {.spec.template.spec.initContainers[*].image} {.spec.template.spec.containers[*].image}{\"\\n\"}{end}'\n"
     "kubectl get deploy -o jsonpath='{range .items[*]}{.metadata.name}: {.spec.template.spec.initContainers[*].image} {.spec.template.spec.containers[*].image}{\"\\n\"}{end}' | grep -w 'busybox:1.36' | cut -d: -f1 > /tmp/vuln.txt\n"
     "cat /tmp/vuln.txt\n\n"
     "# containers[0].image 만 보면 사이드카를, containers[*] 만 보면 init 컨테이너를 놓친다. Pod 를 0개로 내려도 Deployment 는 남아 있어서 다시 늘리면 옛 이미지로 뜬다",
     S3I,
     [chk('이름을 적었다', '[ -s /tmp/vuln.txt ]'),
      chk('그 이미지를 쓰는 Deployment 를 빠짐없이, 그것만 적었다', '[ "$(tr -d " \\r" < /tmp/vuln.txt | grep . | sort -u)" = "$(cat /var/tmp/.lab1430_v)" ]')])


# 4 로그에 찍힌 IP 의 주인
S5 = CLEAN + kk("cat <<'EOF' | @K apply -f - >/dev/null\n" + DEP('web', 2) + DEP('api', 2) + DEP('worker', 1) + r"""EOF
for d in web api worker; do @K rollout status deploy/$d --timeout=120s >/dev/null 2>&1; done
@K get pod -l 'app in (web,api,worker)' -o jsonpath='{range .items[*]}{.metadata.name} {.status.podIP} {.metadata.labels.app}{"\n"}{end}' | grep -v ' $' | sort > /var/tmp/.lab1430_ips
n=$(grep -c . /var/tmp/.lab1430_ips); k=$(( """ + RND + r""" % n + 1 ))
T=$(sed -n "${k}p" /var/tmp/.lab1430_ips)
printf '%s\n%s\n' "$(echo $T | cut -d' ' -f1)" "$(echo $T | cut -d' ' -f3)" > /var/tmp/.lab1430_o
IP=$(echo $T | cut -d' ' -f2)
{ grep -v "^$(echo $T | cut -d' ' -f1) " /var/tmp/.lab1430_ips | { i=10; while read p ip a; do i=$((i+1)); echo "$ip - - [22/Dec/2026:09:$i:00 +0900] \"GET /health HTTP/1.1\" 200 2"; done; }
  for s in 01 03 04 06 07 09; do echo "$IP - - [22/Dec/2026:09:20:$s +0900] \"POST /login HTTP/1.1\" 401 31"; done; } > /tmp/access.log
true""")
b.nt('로그에 찍힌 IP 로 Pod 와 그 Deployment 찾기',
     '`/tmp/access.log` 는 사내 API 게이트웨이의 접속 로그입니다. 한 주소가 로그인 요청(`POST /login`)에서 `401` 을 계속 받고 있는데, 그 주소는 이 네임스페이스의 **Pod IP** 입니다. 어느 Pod 이고 어느 Deployment 의 것인지 찾아 `/tmp/owner.txt` 에 두 줄로 저장하세요.\n\n1. 첫 줄: Pod 이름\n2. 둘째 줄: 그 Pod 를 거느린 Deployment 이름',
     '`kubectl get pods -o wide` 는 Pod 마다 IP 를 보여 줍니다. Pod 를 찾았다면 주인은 이름 모양, 라벨(`--show-labels`), 또는 `metadata.ownerReferences`(ReplicaSet → Deployment)로 거슬러 올라가면 됩니다.',
     "grep ' 401 ' /tmp/access.log | awk '{print $1}' | sort | uniq -c\n"
     "IP=$(grep ' 401 ' /tmp/access.log | awk '{print $1}' | sort -u)\n"
     "kubectl get pods -o wide | grep -w \"$IP\"\n"
     "P=$(kubectl get pods -o jsonpath='{range .items[*]}{.metadata.name} {.status.podIP}{\"\\n\"}{end}' | awk -v ip=\"$IP\" '$2==ip {print $1}')\n"
     "RS=$(kubectl get pod $P -o jsonpath='{.metadata.ownerReferences[0].name}')\n"
     "D=$(kubectl get rs $RS -o jsonpath='{.metadata.ownerReferences[0].name}')\n"
     "printf '%s\\n%s\\n' \"$P\" \"$D\" > /tmp/owner.txt\n"
     "cat /tmp/owner.txt\n\n"
     "# Pod IP 는 Pod 를 다시 만들면 바뀐다. 오래된 로그의 IP 라면 지금은 다른 Pod 의 것일 수 있으니 시각을 함께 본다",
     S5,
     [chk('두 줄을 저장했다', '[ "$(grep -c . /tmp/owner.txt 2>/dev/null)" = 2 ]'),
      chk('그 IP 의 Pod 와 Deployment 가 맞다', same_file('/tmp/owner.txt', '/var/tmp/.lab1430_o'))])

# 5 줄일 때 일하는 Pod 남기기
# setup 이 일하지 않는 두 Pod 에 pod-deletion-cost 100 을 미리 달아 둔다. 주석이 없는 일하는 Pod 는 비용 0 이라 그냥 줄이면 늘 그 Pod 가 먼저 지워진다
# (준비된 시각·UID 로 정하는 운에 맡기지 않는다). 다른 Pod 를 직접 지우고 줄이는 우회는 ReplicaSet 의 SuccessfulCreate 이벤트 수(처음 3)로 막는다.
RSEV = kk("@K get events --field-selector involvedObject.uid=$(cat /var/tmp/.lab1430_rs),reason=SuccessfulCreate -o name 2>/dev/null | wc -l")
S5D = CLEAN + kk("""cat <<'EOF' | @K apply -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: worker}
spec:
  replicas: 3
  selector: {matchLabels: {app: worker}}
  template:
    metadata: {labels: {app: worker}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: [sh, -c, 'echo "worker up, waiting for jobs"; exec sleep 7200']
        """ + RES + """
EOF
@K rollout status deploy/worker --timeout=120s >/dev/null 2>&1
P=$(@K get pod -l app=worker -o name | sed 's|pod/||' | sort | sed -n "$(( """ + RND + """ % 3 + 1 ))p")
for q in $(@K get pod -l app=worker -o name | sed 's|pod/||'); do [ "$q" = "$P" ] || @K annotate pod $q controller.kubernetes.io/pod-deletion-cost=100 >/dev/null; done
J=$(( """ + RND + """ % 9000 + 1000 ))
@K exec $P -- sh -c "echo 'job $J started: nightly settlement (about 2h)' > /proc/1/fd/1"
@K get pod $P -o jsonpath='{.metadata.uid}' > /var/tmp/.lab1430_u
@K get rs -l app=worker -o jsonpath='{.items[0].metadata.uid}' > /var/tmp/.lab1430_rs
for i in $(seq 1 20); do [ "$(""" + RSEV + """)" -ge 3 ] && break; sleep 1; done
true""")
b.nt('Pod 수를 줄이면서 일하는 Pod 는 남기기',
     'Deployment `worker` 의 Pod 3개 중 **하나만** 지금 두 시간짜리 정산 작업을 돌리고 있습니다(그 Pod 의 로그에 `job ... started` 가 찍혀 있습니다). 비용을 줄이려고 Deployment 를 **1개로 줄여야** 하는데, 그냥 줄이면 그 Pod 가 지워집니다.\n\n일하는 Pod 는 그대로 남기고 `worker` 를 1개로 줄이세요. Pod 를 직접 지우거나 다시 만들지 않습니다(채점은 Pod 가 새로 만들어진 적이 있는지도 봅니다).',
     'ReplicaSet 은 Pod 를 줄일 때 정해진 기준(준비 안 된 것, 준비된 지 짧은 것, 재시작이 많은 것 …)으로 지울 Pod 를 고릅니다. 그 기준보다 먼저 보는 값으로, Pod 에 주석 `controller.kubernetes.io/pod-deletion-cost` 를 달아 "지우는 비용"을 알려 줄 수 있어요. 비용이 **낮은** Pod 부터 지웁니다. 먼저 Pod 마다 로그와 이미 달린 주석(`kubectl get pod -o yaml` 의 `annotations`)을 보세요.',
     "kubectl logs -l app=worker --prefix\n"
     "P=$(kubectl logs -l app=worker --prefix | grep 'job .* started' | sed 's|^\\[pod/\\([^/]*\\)/.*|\\1|')\n"
     "echo $P\n"
     "kubectl get pod -l app=worker -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.annotations.controller\\.kubernetes\\.io/pod-deletion-cost}{\"\\n\"}{end}'\n"
     "kubectl annotate pod $P controller.kubernetes.io/pod-deletion-cost=1000\n"
     "kubectl scale deploy/worker --replicas=1\n"
     "sleep 3; kubectl get pods -l app=worker\n\n"
     "# 주석이 없는 Pod 의 비용은 0 이다. 여기서는 일하지 않는 두 Pod 에 이미 100 이 달려 있어서, 그냥 줄이면 비용이 가장 낮은(0) 일하는 Pod 가 먼저 지워진다. 일하는 Pod 에 더 큰 값을 달면 나머지가 먼저 지워진다. 비용은 줄일 때 참고하는 값일 뿐 Pod 를 지키는 보장은 아니다(롤아웃·노드 장애에는 쓰이지 않는다). 다른 Pod 를 직접 지우면 ReplicaSet 이 그 자리를 새 Pod 로 채운다",
     S5D,
     [chk('Deployment 를 1개로 줄였다', "[ \"$(" + K + " get deploy worker -o jsonpath='{.spec.replicas}')\" = 1 ]"),
      chk('Pod 를 새로 만들게 하지 않았다', '[ -s /var/tmp/.lab1430_rs ] && [ "$(' + RSEV + ')" -le 3 ]'),
      chk('일하던 Pod 만 남았다', "for i in 1 2 3 4 5 6 7 8; do l=$(" + K + " get pod -l app=worker -o jsonpath='{range .items[*]}{.metadata.uid} {.metadata.deletionTimestamp}{\"\\n\"}{end}' | awk 'NF==1 {print $1}'); [ \"$(echo \"$l\" | grep -c .)\" = 1 ] && break; sleep 1; done; [ \"$(echo \"$l\" | grep -c .)\" = 1 ] && [ \"$l\" = \"$(cat /var/tmp/.lab1430_u)\" ]")])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: EX + '''# 401 을 받은 주소를 찾는다
grep ' 401 ' /tmp/access.log | cut -d' ' -f1 | sort | uniq -c

# 그 IP 를 가진 Pod 를 찾는다
kubectl get pods -o wide | grep -w 10.42.0.57

# Pod 의 주인은 ReplicaSet 이고, 그 ReplicaSet 의 주인이 Deployment 다
kubectl describe pod api-7c5d8f9b64-q2w8n | grep 'Controlled By'
kubectl describe rs api-7c5d8f9b64 | grep 'Controlled By'

printf '%s\\n' api-7c5d8f9b64-q2w8n api > /tmp/owner.txt
cat /tmp/owner.txt

# Pod IP 는 Pod 를 다시 만들면 바뀐다. 오래된 로그의 IP 라면 지금은 다른 Pod 의 것일 수 있으니 시각을 함께 본다''',
    5: EX + '''# 어느 Pod 의 로그에 job ... started 가 있는지 본다. 줄 머리의 pod/ 와 / 사이가 Pod 이름이다
kubectl logs -l app=worker --prefix

# 이미 달린 "지우는 비용" 을 본다. 비용 줄은 바로 아래 name: 의 Pod 것이다. 일하지 않는 두 Pod 에만 100 이 있다
kubectl get pod -l app=worker -o yaml | grep -E '^    name:|pod-deletion-cost'

# 일하는 Pod 에 더 큰 비용을 달아 나머지가 먼저 지워지게 하고 줄인다
kubectl annotate pod worker-84d7f6c9b-h5n3v controller.kubernetes.io/pod-deletion-cost=1000
kubectl scale deploy/worker --replicas=1
sleep 3
kubectl get pods -l app=worker

# 주석이 없는 Pod 의 비용은 0 이라, 그냥 줄이면 일하는 Pod 가 가장 먼저 지워진다
# 비용은 줄일 때 참고하는 값일 뿐 Pod 를 지키는 보장은 아니다(롤아웃·노드 장애에는 쓰이지 않는다). 다른 Pod 를 직접 지우면 ReplicaSet 이 그 자리를 새 Pod 로 채운다''',
})

if __name__ == '__main__':
    preview(b)
