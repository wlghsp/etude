import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1429: k8s 단원 64(컨테이너 실행·재시작·Deployment 읽기) 쉬운 실습 — 컨테이너의 시각과 로그 읽기. 실습 5개(퀴즈 없음).
# 퀴즈 311(컨테이너 실행과 점검 2/2: 프로브·logs) 뒤에 둔다(최종 순서는 리드가 정한다).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(/tmp/fill/brief.md, k8s_add.md, 배정 1429·1430).
# 비교한 세트: 단원 64 전부(퀴즈 208·309·211·310·214·311·217·312·220·313, 실습 629·942·756·483·496·339·654·672·493·695·713·808)와
#   k8s 분야 터미널 제목·본문 전체(regexp 조회). 특히 182:3(--since 와 --timestamps, 선택형만), 20:5·310:9(--tail), 713:5(--timestamps 로 간격 읽기),
#   487:8(logs -l --prefix), 339:4(--previous), 654·483(restartCount·lastState 종료 코드), 771:3(어느 컨테이너가 준비 안 됨), 670·946(Pod 를 트래픽에서 빼기),
#   756:1(만든 직후 rollout status 로 기다리는 스크립트), 942:2(Job 을 wait 로 기다리기), 672:4(imageID 로 digest 읽기 — 그래서 imageID 문제는 뺐다),
#   194:9·494:5(Downward API·resourceFieldRef).
# 겹치지 않게 고른 것(regexp 조회, 2026-12-22):
#   1 logs --since 로 최근 몇 초만 — 터미널 0건(선택형 182:3 뿐). --tail 로 맞추지 못하게 1초에 찍는 줄 수가 들쭉날쭉하다(1~3줄, 세 번에 한 번꼴로 20~60줄 몰아 찍기).
#     채점: 마지막 줄 시각에서 거슬러 8초(9초 구간)는 빠짐없이, 10초보다 오래된 줄은 없어야 하고,
#     맨 앞 줄과 같은 회차(한꺼번에 찍은 줄 묶음)는 다 들어 있어야 한다 — --since=8s 이하는 앞 구간을 놓치고, --tail=N 은 거의 늘 묶음 가운데를 잘라 실패한다.
#   2 Pod 를 만든 시각과 지금 컨테이너가 시작한 시각(creationTimestamp 대 state.running.startedAt) — 'startedAt' 터미널은 713:6(StartError) 뿐.
#   3 준비 안 됨이 된 시각(Ready 조건의 lastTransitionTime) — 'lastTransitionTime' 0건.
#   4 logs -f 로 특정 줄이 나올 때까지 기다리는 스크립트 — 'logs -f' 는 선택형 182:7 뿐. 756:1 은 rollout status, 942:2 는 Job 의 wait.
#     채점은 둘로 나눈다: 이미 done 이 나온 Pod 는 3초 안에 끝나야 하고(정해진 시간 sleep 하는 스크립트를 막는다), 3~4초 뒤 done 을 찍는 새 Pod 는 기다렸다가 끝나야 한다. 각 체크 15초 안.
#   5 이미지가 넣어 둔 환경 변수(스펙에 없는 NGINX_VERSION) — 'NGINX_VERSION' 0건.
# 이미지는 busybox:1.36, nginx:1.26-alpine·1.27-alpine(quest-images.txt). 모든 Pod 는 terminationGracePeriodSeconds 1, 작은 requests·limits(쿼터 pods=12).
# 기대값은 클러스터가 정하는 값(시각·로그·이미지 환경 변수)이라 채점이 API 에서 다시 읽는다. 학습자가 고칠 수 있는 /tmp 에서 기대값을 뽑지 않는다.

K = 'kubectl -n "$NS"'
def kk(s): return s.replace('@K', K)

CLEAN = kk(r"""rm -f /tmp/*.txt /tmp/*.log /tmp/*.sh /var/tmp/.lab1429_*
@K delete deploy --all --ignore-not-found --wait=false >/dev/null 2>&1
for i in $(seq 1 60); do @K delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; [ -z "$(@K get pod -o name 2>/dev/null)" ] && break; sleep 1; done
""")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
RND = '$(od -An -N2 -tu2 /dev/urandom | tr -d " ")'

b = SetBuilder(1429, 'k8s 컨테이너 시각과 로그 읽기 손연습: 최근 10초 로그, 컨테이너가 다시 뜬 시각, 준비 안 됨이 된 시각, 로그 줄 기다리기, 이미지가 넣은 환경 변수',
               '장애를 볼 때 자주 묻는 "언제"와 "지금 무엇이 돌고 있나"를 직접 읽어 봅니다. 최근 몇 초 로그만 뽑고, Pod 가 만들어진 시각과 컨테이너가 다시 뜬 시각을 가려 읽고, Pod 가 준비 안 됨으로 바뀐 시각을 찾고, 로그에 원하는 줄이 나올 때까지 기다리는 스크립트를 쓰고, 이미지가 컨테이너에 넣어 둔 환경 변수를 꺼내 봅니다.',
               'k8s', 'k8s', 64, 159, '🔧',
               [{"title": "kubectl logs", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/"},
                {"title": "Pod 수명 주기 (조건과 컨테이너 상태)", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/"},
                {"title": "kubectl exec", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_exec/"}], 1429)
b.use_case = '장애 알림을 받고 "방금 무슨 로그가 났나, 언제부터 이상했나, 지금 도는 건 정확히 몇 버전인가"를 빠르게 확인할 때 써요.'

# 1 최근 10초 로그만
S1 = CLEAN + kk(r"""cat <<'EOF' | @K apply -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: ticker}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    """ + RES + r"""
    command: [sh, -c, 'i=0; while true; do i=$((i+1)); t=$(date +%s); n=$((RANDOM % 3 + 1)); [ $((RANDOM % 3)) = 0 ] && n=$((n + 20 + RANDOM % 40)); j=0; while [ $j -lt $n ]; do j=$((j+1)); echo "tick $t $i-$j"; done; sleep 1; done']
EOF
@K wait --for=condition=Ready pod/ticker --timeout=90s >/dev/null 2>&1
sleep 20""")
F1 = '/tmp/recent.log'
L1 = 'L=/var/tmp/.lab1429_l; ' + K + ' logs ticker > $L 2>/dev/null; '
b.nt('최근 10초 동안 찍힌 로그만 뽑기',
     'Pod `ticker` 는 1초마다 `tick 시각 번호` 줄을 몇 줄씩 씁니다(때로는 한꺼번에 수십 줄). 장애 알림이 막 와서, **지금부터 거슬러 10초 동안** 찍힌 줄만 보려 합니다. 그 줄들을 고치지 않고 그대로 `/tmp/recent.log` 에 저장하세요.\n\n- 10초 안의 줄은 빠짐없이 들어 있어야 합니다\n- 그보다 오래된 줄은 넣지 않습니다',
     '줄 수로 자르면(`--tail`) 1초에 몇 줄이 찍히느냐에 따라 시간이 달라지고, 이 Pod 는 초마다 줄 수가 다릅니다. `kubectl logs` 에는 줄 수가 아니라 **시간**으로 자르는 옵션이 있어요(`kubectl logs --help` 에서 `since` 를 찾아보세요). 시각을 앞에 붙이는 옵션은 쓰지 마세요. 줄 모양이 바뀝니다.',
     "kubectl logs ticker --since=10s > /tmp/recent.log\n"
     "head -3 /tmp/recent.log; tail -3 /tmp/recent.log\n\n"
     "# --since=10s 는 '지금부터 10초 전 이후'에 찍힌 줄만 준다(5m, 1h 처럼도 쓴다). --tail=N 은 줄 수라서, 로그가 많을 때는 몇 초치밖에 안 되고 적을 때는 몇 시간치가 된다",
     S1,
     [chk('로그 줄을 저장했다', '[ -s ' + F1 + ' ] && [ "$(grep -c . ' + F1 + ')" -ge 6 ]'),
      chk('모든 줄이 Pod 로그에 실제로 있는 줄 그대로다', L1 + '[ -s "$L" ] && ! grep -vxF -f "$L" ' + F1 + ' >/dev/null'),
      chk('마지막 줄에서 거슬러 10초 안의 줄이 빠짐없고, 오래된 줄은 없다',
          L1 + r"""last=$(awk '$1=="tick"{print $2}' """ + F1 + r""" | sort -n | tail -1); [ -n "$last" ] &&
awk -v a=$((last-8)) -v b=$last '$1=="tick" && $2>=a && $2<=b' "$L" > "$L.w" && [ -s "$L.w" ] && ! grep -vxF -f """ + F1 + r""" "$L.w" >/dev/null &&
[ -z "$(awk -v o=$((last-10)) '$2<o' """ + F1 + r""")" ] && [ "$last" -ge $(( $(stat -c %Y """ + F1 + r""") - 20 )) ] &&
g=$(awk '$1=="tick"{split($3,x,"-"); print x[1]; exit}' """ + F1 + r"""); [ -n "$g" ] &&
[ "$(awk -v g=$g '$1=="tick"{split($3,x,"-"); if (x[1]==g) n++} END{print n+0}' """ + F1 + r""")" = "$(awk -v g=$g '$1=="tick"{split($3,x,"-"); if (x[1]==g) n++} END{print n+0}' "$L")" ]""")])

# 2 Pod 를 만든 시각 대 컨테이너가 시작한 시각
S2 = CLEAN + kk(r"""S=$(( """ + RND + r""" % 7 + 8 ))
cat <<EOF | @K apply -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: api}
spec:
  terminationGracePeriodSeconds: 1
  volumes: [{name: state, emptyDir: {}}]
  containers:
  - name: main
    image: busybox:1.36
    """ + RES + r"""
    volumeMounts: [{name: state, mountPath: /state}]
    command: [sh, -c, 'echo starting; if [ -f /state/once ]; then echo up; exec sleep 7200; fi; touch /state/once; sleep $S; echo "lost db connection"; exit 1']
EOF
for i in $(seq 1 90); do r=$(@K get pod api -o jsonpath='{.status.containerStatuses[0].restartCount} {.status.containerStatuses[0].ready}' 2>/dev/null); [ "$r" = "1 true" ] && break; sleep 1; done""")
G2 = kk("@K get pod api -o jsonpath=")
b.nt('Pod 를 만든 시각과 컨테이너가 다시 뜬 시각 가려 읽기',
     'Pod `api` 의 컨테이너가 한 번 죽었다가 다시 떴습니다. 장애 기록을 쓰려고 두 시각을 적어야 합니다. `/tmp/times.txt` 에 두 줄로 저장하세요.\n\n1. 첫 줄: **Pod 가 만들어진** 시각\n2. 둘째 줄: **지금 돌고 있는 컨테이너가 시작한** 시각\n\n시각은 API 가 보여 주는 모양 그대로(예: `2026-01-02T03:04:05Z`) 적습니다.',
     '`kubectl get pod api -o yaml` 을 열면 `metadata` 쪽에 Pod 를 만든 시각이, `status.containerStatuses` 안에 컨테이너의 지금 상태(`state`)와 직전 상태(`lastState`)가 각각 시작 시각을 들고 있습니다. 값 하나만 꺼낼 때는 `-o jsonpath=\'{...}\'` 를 쓰세요.',
     "kubectl get pod api -o yaml | grep -n -i -E 'creationTimestamp|startedAt|finishedAt'\n"
     "kubectl get pod api -o jsonpath='{.metadata.creationTimestamp}{\"\\n\"}' > /tmp/times.txt\n"
     "kubectl get pod api -o jsonpath='{.status.containerStatuses[0].state.running.startedAt}{\"\\n\"}' >> /tmp/times.txt\n"
     "cat /tmp/times.txt\n\n"
     "# kubectl get pods 의 AGE 는 Pod 를 만든 때부터 잰다. 컨테이너가 다시 떠도 Pod 는 그대로라 AGE 는 줄지 않는다. 지금 컨테이너가 언제 떴는지는 state.running.startedAt, 죽은 컨테이너가 언제 시작해 언제 끝났는지는 lastState.terminated 에 있다",
     S2,
     [chk('두 줄을 저장했다', '[ "$(grep -c . /tmp/times.txt 2>/dev/null)" = 2 ]'),
      chk('첫 줄이 Pod 를 만든 시각이다', 'l=$(sed -n 1p /tmp/times.txt | tr -d " \\r"); c=$(' + G2 + "'{.metadata.creationTimestamp}'); s=$(" + G2 + "'{.status.startTime}'); [ -n \"$c\" ] && { [ \"$l\" = \"$c\" ] || [ \"$l\" = \"$s\" ]; }"),
      chk('둘째 줄이 지금 컨테이너가 시작한 시각이다', 'l=$(sed -n 2p /tmp/times.txt | tr -d " \\r"); r=$(' + G2 + "'{.status.containerStatuses[0].state.running.startedAt}'); [ -n \"$r\" ] && [ \"$l\" = \"$r\" ]")])

# 3 준비 안 됨이 된 시각
S3 = CLEAN + kk(r"""D=$(( """ + RND + r""" % 5 + 5 ))
cat <<EOF | @K apply -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: gate}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    """ + RES + r"""
    command: [sh, -c, 'touch /tmp/ready; sleep $D; rm -f /tmp/ready; echo "cache warmup failed"; exec sleep 7200']
    readinessProbe: {exec: {command: [cat, /tmp/ready]}, periodSeconds: 1, failureThreshold: 1}
EOF
@K wait --for=condition=Ready pod/gate --timeout=90s >/dev/null 2>&1
for i in $(seq 1 40); do [ "$(@K get pod gate -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}' 2>/dev/null)" = False ] && break; sleep 1; done""")
b.nt('Pod 가 준비 안 됨으로 바뀐 시각 찾기',
     'Pod `gate` 는 떠 있지만(`Running`) 지금은 `READY 0/1` 이라 트래픽을 받지 못합니다. 처음에는 준비된 상태였다가 어느 순간 바뀌었습니다. **준비 안 됨으로 바뀐 시각**을 `/tmp/notready.txt` 에 저장하세요(API 가 보여 주는 모양 그대로, 예: `2026-01-02T03:04:05Z`).',
     'Pod 의 `status.conditions` 에는 `Ready` 같은 조건마다 지금 값(`status`)과 그 값으로 **마지막으로 바뀐 시각**이 함께 들어 있습니다. `kubectl get pod gate -o yaml` 에서 찾아보세요. 이벤트의 시각은 점검이 실패한 때라 조건이 바뀐 때와 다를 수 있어요.',
     "kubectl get pod gate\n"
     "kubectl get pod gate -o jsonpath='{range .status.conditions[*]}{.type} {.status} {.lastTransitionTime}{\"\\n\"}{end}'\n"
     "kubectl get pod gate -o jsonpath='{.status.conditions[?(@.type==\"Ready\")].lastTransitionTime}' > /tmp/notready.txt\n"
     "cat /tmp/notready.txt\n\n"
     "# 조건의 lastTransitionTime 은 status 가 True ↔ False 로 바뀐 때다. Ready 가 False 인 지금은 '언제부터 트래픽에서 빠졌나'가 된다. describe 의 Conditions 표에는 이 시각이 나오지 않는다",
     S3,
     [chk('시각을 저장했다', '[ -s /tmp/notready.txt ]'),
      chk('Pod 가 아직 준비 안 됨이다', "[ \"$(" + K + " get pod gate -o jsonpath='{.status.conditions[?(@.type==\"Ready\")].status}')\" = False ]"),
      chk('준비 안 됨으로 바뀐 시각이다', 'l=$(tr -d " \\r\\n" < /tmp/notready.txt); a=$(' + K + " get pod gate -o jsonpath='{.status.conditions[?(@.type==\"Ready\")].lastTransitionTime}'); c=$(" + K + " get pod gate -o jsonpath='{.status.conditions[?(@.type==\"ContainersReady\")].lastTransitionTime}'); [ -n \"$a\" ] && { [ \"$l\" = \"$a\" ] || [ \"$l\" = \"$c\" ]; }")])

# 4 로그에 줄이 나올 때까지 기다리는 스크립트
def MIG(name, delay, tok):
    return f"""apiVersion: v1
kind: Pod
metadata: {{name: {name}, labels: {{lab: s1429}}}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sh, -c, 'i=1; while [ $i -le {delay} ]; do echo "migrating step $i"; i=$((i+1)); sleep 1; done; echo "done id={tok}"; while true; do echo "idle"; sleep 1; done']
"""
S4 = CLEAN + kk(r"""cat <<EOF | @K apply -f - >/dev/null
""" + MIG('migrate', 15, 'm$(date +%s)').replace('$i', '\\$i').replace('$((', '\\$((') + r"""EOF
@K wait --for=condition=Ready pod/migrate --timeout=90s >/dev/null 2>&1
true""")
b.nt('로그에 완료 줄이 나올 때까지 기다리는 스크립트',
     'DB 마이그레이션 Pod 는 끝나도 종료하지 않고 `idle` 을 계속 찍습니다. 그래서 배포 스크립트가 로그에 `done id=...` 줄이 **나올 때까지 기다렸다가** 다음 단계로 가야 합니다.\n\n`/tmp/wait-done.sh` 를 만드세요. `sh /tmp/wait-done.sh Pod이름` 으로 부르면:\n\n- 로그에 `done` 으로 시작하는 줄이 나올 때까지 기다리고(이미 나왔다면 바로)\n- 그 줄 **하나만** 그대로 출력한 뒤\n- 종료 코드 0 으로 끝납니다\n\n연습용 Pod `migrate` 는 뜬 지 15초쯤 지나야 `done` 을 찍습니다. 채점은 이름이 다른 새 Pod 로, `done` 이 이미 나온 뒤(이때는 2~3초 안에 끝나야 합니다)와 나오기 전에 한 번씩 스크립트를 부릅니다.',
     '`kubectl logs` 에 로그를 계속 따라가며 보여 주는 옵션이 있습니다(`tail -f` 와 같은 글자). 그 출력을 `grep` 으로 받되, 처음 맞는 한 줄에서 멈추게 하는 옵션을 쓰세요. 따라가기만 하고 멈추지 않으면 스크립트가 끝나지 않습니다.',
     "cat > /tmp/wait-done.sh <<'EOF'\n#!/bin/sh\n# 사용법: sh /tmp/wait-done.sh Pod이름\nkubectl logs -f \"$1\" | grep -m1 '^done'\nEOF\n"
     "time sh /tmp/wait-done.sh migrate\necho \"종료 코드 $?\"\n\n"
     "# logs -f 는 지난 로그를 먼저 보여 준 뒤 새 줄을 기다린다. grep -m1 은 첫 줄을 찾으면 끝나고, kubectl 은 다음 줄을 쓰려다 파이프가 닫힌 것을 알고 끝난다(그래서 idle 이 계속 찍히는 동안은 바로 멈춘다). sleep 으로 어림잡으면 느린 날엔 놓치고 빠른 날엔 시간을 버린다",
     S4,
     [chk('스크립트가 있다', '[ -s /tmp/wait-done.sh ]'),
      chk('이미 done 이 나온 Pod 면 기다리지 않고 바로 그 줄을 출력하고 끝난다',
          kk(r"""n=a$(date +%s); tok=t""" + RND + r"""
cat <<EOF | @K apply -f - >/dev/null
""" + MIG('$n', '0', '$tok').replace('$i', '\\$i').replace('$((', '\\$((') + r"""EOF
@K wait --for=condition=Ready pod/$n --timeout=5s >/dev/null 2>&1
for w in 1 2 3 4 5 6; do @K logs $n 2>/dev/null | grep -q '^done' && break; sleep 0.5; done
O=/var/tmp/.lab1429_a; rm -f $O $O.rc
( timeout 4 sh /tmp/wait-done.sh $n > $O 2>/dev/null; echo $? > $O.rc ) >/dev/null 2>&1 &
w=0; while [ ! -s $O.rc ] && [ $w -lt 6 ]; do sleep 0.5; w=$((w+1)); done
@K delete pod $n --grace-period=0 --force --wait=false >/dev/null 2>&1
[ "$(cat $O.rc 2>/dev/null)" = 0 ] && [ "$(cat $O)" = "done id=$tok" ]""")),
      chk('done 이 나오기 전에 부르면 기다렸다가 그 줄만 출력하고 성공으로 끝난다',
          kk(r"""n=w$(date +%s); tok=t""" + RND + r"""; D=$(( """ + RND + r""" % 2 + 3 ))
cat <<EOF | @K apply -f - >/dev/null
""" + MIG('$n', '$D', '$tok').replace('$i', '\\$i').replace('$((', '\\$((') + r"""EOF
@K wait --for=condition=Ready pod/$n --timeout=4s >/dev/null 2>&1
O=/var/tmp/.lab1429_w; rm -f $O $O.rc
( timeout 7 sh /tmp/wait-done.sh $n > $O 2>/dev/null; echo $? > $O.rc ) >/dev/null 2>&1 &
w=0; while [ ! -s $O.rc ] && [ $w -lt 15 ]; do sleep 0.5; w=$((w+1)); done
@K delete pod $n --grace-period=0 --force --wait=false >/dev/null 2>&1
[ "$(cat $O.rc 2>/dev/null)" = 0 ] && [ "$(cat $O)" = "done id=$tok" ]"""))])

# 5 이미지가 넣어 둔 환경 변수
S5 = CLEAN + kk(r"""case $(( """ + RND + r""" % 2 )) in 0) V=1.26-alpine;; *) V=1.27-alpine;; esac
cat <<EOF | @K apply -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: web}
spec:
  replicas: 1
  selector: {matchLabels: {app: web}}
  template:
    metadata: {labels: {app: web}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: nginx
        image: nginx:$V
        env: [{name: APP_ENV, value: prod}]
        resources: {requests: {cpu: 5m, memory: 16Mi}, limits: {cpu: 100m, memory: 64Mi}}
EOF
@K rollout status deploy/web --timeout=120s >/dev/null 2>&1
true""")
b.nt('이미지가 컨테이너에 넣어 둔 환경 변수 꺼내기',
     'Deployment `web` 은 nginx 이미지를 `1.27-alpine` 처럼 버전 앞자리까지만 적힌 태그로 씁니다. 보안 공지가 패치 번호까지 적혀 있어, 이 컨테이너에 든 nginx 가 **정확히 몇 버전인지** 알아야 합니다.\n\n공식 nginx 이미지는 자기 버전을 환경 변수 `NGINX_VERSION` 으로 넣어 둡니다. Deployment 스펙의 `env` 에는 없는 변수입니다. 돌고 있는 컨테이너에서 그 값을 읽어 `/tmp/nginx_version.txt` 에 값만 저장하세요(예: `1.25.3`).',
     '`kubectl get deploy web -o yaml` 의 `env` 에는 `APP_ENV` 하나뿐입니다. 컨테이너 안에서 보이는 환경 변수에는 이미지가 넣은 것도 함께 있어요. `kubectl exec` 는 `deploy/이름` 으로 불러도 그 Deployment 의 Pod 하나에서 실행됩니다. 환경 변수 하나만 보는 명령은 `printenv 이름` 입니다.',
     "kubectl get deploy web -o jsonpath='{.spec.template.spec.containers[0].env}'; echo\n"
     "kubectl exec deploy/web -- env | sort\n"
     "kubectl exec deploy/web -- printenv NGINX_VERSION > /tmp/nginx_version.txt\n"
     "cat /tmp/nginx_version.txt\n\n"
     "# 컨테이너의 환경 변수 = 이미지가 넣은 것(ENV) + 스펙의 env + 쿠버네티스가 넣은 것(KUBERNETES_SERVICE_HOST, HOSTNAME 등). 이름이 겹치면 스펙의 env 가 이긴다",
     S5,
     [chk('값을 저장했다', '[ -s /tmp/nginx_version.txt ]'),
      chk('컨테이너 안의 nginx 버전과 같다', 'v=$(' + K + ' exec deploy/web -- printenv NGINX_VERSION 2>/dev/null | tr -d "\\r"); [ -n "$v" ] && [ "$(tr -d " \\r\\n" < /tmp/nginx_version.txt)" = "$v" ]')])

if __name__ == '__main__':
    preview(b)
