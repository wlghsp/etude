import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 818: 클러스터 운영·보안 손연습 4 — 내 네임스페이스의 보안·접근 사고를 실제 상태로 읽고 고치기.
# 단원 29 (클러스터 운영·보안) 의 손연습 세트. 표시 순서 90, pos_seed 818.
#
# 2026-11-28 로컬 k3d(k3s v1.35.5)에서 학습자 역할(edit, baseline 강제 라벨, etude 쿼터·LimitRange)로 측정한 것:
#  - Role·RoleBinding 을 만들거나 읽을 수 없다(805 가 확인). 그래서 "403 을 권한 추가로 푸는" 과제는 못 만든다. 이 네임스페이스에서 권한이 있는 계정은 learner 하나뿐이고 default 는 아무것도 못 한다.
#  - `--as` 는 내 네임스페이스의 서비스 어카운트만 된다(kube-system 계정·사용자·그룹은 `cannot impersonate` Forbidden) → 선택형 1.
#  - 정책 컨트롤러는 egress 정책을 바로 집행한다(정책을 만들면 같은 초에 이름 조회·접속이 막힌다). 거부는 `Connection refused` 나 조회 시간 초과로 보인다.
#  - baseline 강제 네임스페이스에서 `kubectl apply` 는 "would violate PodSecurity" 경고를 찍고(적용은 됨), Job 은 Pod 를 만들지 못해 FailedCreate 이벤트를 계속 남긴다(Job 은 실패하지 않고 재시도한다).
#  - 같은 Pod 안에서 shareProcessNamespace: true 면 옆 컨테이너(둘 다 root)가 /proc/N/environ 을 읽는다. 옆 컨테이너를 uid 1000 으로 돌리면 읽지 못한다(ptrace 접근 검사).
#
# 겹침 점검(DB 의 k8s terminal 677개 제목 + 단원 29 짝 세트 119·120·121·424·511·631·632·636·714·750·805 + new_sets 의 set64x~set815 과제·퀴즈 제목, 중요한 것은 본문까지 읽음):
#  1 필요 없는 API 토큰: 481:4·683:5·295:8·683:8·153:12 는 "끄기/켜기" 한 가지 방식이다. 여기는 다섯 앱의 Pod 를 직접 열어 서비스 어카운트 설정이 Pod 설정에 덮이는 경우(invoice),
#    automount 는 껐지만 projected 볼륨으로 따로 붙은 토큰(mailer), default 계정의 자동 마운트(catalog)를 가려내고 API 를 쓰는 watcher 는 살려 두는 점검이다(실제 토큰으로 auth whoami). 799:2 는 root 점검이라 주제가 다르다.
#  2 CronJob·Job 이 보안 수준에 막힘: 632:4/5 는 Deployment, 809:4 는 쿼터 때문에 Pod 가 없는 Job 이다. 여기는 거부 사유(init 의 NET_ADMIN + 메인의 privileged)를 Job 이벤트에서 읽고,
#    허용 목록의 NET_BIND_SERVICE 는 남겨 둔 채 필요한 항목만 고친다. 670:1·2 는 capability 를 켜는 쪽, 740:2 는 seccomp 이다.
#  3 egress 정책에 DNS 허용을 넣었지만 이름 조회가 안 됨: 646:6·670:6·298:13 은 정책 작성(스펙 채점)이다. 여기는 name=kube-system 라벨이 실제로 없어 아무것도 선택되지 않는 정책을 고치고, 실제 접속으로 채점한다(740:6 은 API 서버 주소).
#  4 Service 포트 80 을 열었는데 접속 안 됨: 정책은 Service 포트가 아니라 Pod 가 받는 포트(targetPort)로 판단한다는 점. 718·720:7·740:5 와 달리 targetPort 가 원인이다(grep 으로 정책+targetPort 조합은 없음).
#  5 로그에 비밀번호가 찍힘: 714:7(평문 value 찾기)·645·750:2(어노테이션 평문)·740:3(파일 권한)과 달리, envFrom 으로 받은 값이 시작 로그와 /proc/1/environ 에 남는 것을 파일 전달(_FILE 규약)로 바꾼다. 로그·환경·정의 세 곳을 모두 채점한다.
#  6 옆 컨테이너가 읽는 비밀: 496:7·198 은 shareProcessNamespace 로 프로세스를 "보는" 쪽이다. 여기는 그 공유 때문에 사이드카가 app 의 환경 변수(비밀)를 읽는 사고를 점검하고 끈다(옆 컨테이너를 비루트로 돌려도 통과).
# 퀴즈: 가장(impersonate) 범위(511:10·636:10 은 --as 옵션 이름), /proc/1/environ(없음), 요청 처리 순서(없음). DNS·토큰·egress 퀴즈(166·298·295·683·153·750)는 피했다.
# 이미지는 busybox:1.36 만 쓴다(quest-images.txt 에 있음). 모든 Pod 는 terminationGracePeriodSeconds 1, 요청은 LimitRange 기본값(50m)이라 작다. 만든 Pod 는 최대 4개(쿼터 12).
# 값(토큰)은 $NS 의 md5 에서 실행마다 다르게 계산하고, 학습자가 고칠 수 있는 오브젝트의 값은 정답으로 쓰지 않는다.

K = 'kubectl -n "$NS"'
def sh(s): return s.replace('@K', K)

DOCS = [{"title": "Pod 보안 표준 (Pod Security Standards)", "url": "https://kubernetes.io/docs/concepts/security/pod-security-standards/"},
        {"title": "서비스 어카운트 토큰 자동 마운트 끄기", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/"},
        {"title": "네트워크 정책 (NetworkPolicy)", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"},
        {"title": "Secret 을 안전하게 쓰기", "url": "https://kubernetes.io/docs/concepts/security/secrets-good-practices/"},
        {"title": "Pod 안의 프로세스 네임스페이스 공유", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/share-process-namespace/"}]

b = SetBuilder(818, '클러스터 운영·보안 실습: 필요 없는 API 토큰, 거부되는 정기 작업, 이름 조회가 막힌 앱, 포트가 어긋난 접속 정책, 로그에 찍히는 비밀번호, 옆 컨테이너가 읽는 비밀',
               '어려운 실습이에요. 막히면 힌트와 풀이를 보며 따라 해도 완료로 인정돼요. 내 네임스페이스에서 일어나는 보안·접근 사고를 실제 상태로 읽고 고칩니다. 쓰지도 않는 API 토큰이 들어 있는 Pod 가려내기, 보안 수준에 막혀 Pod 를 만들지 못하는 정기 작업, 이름 조회가 막힌 앱, Service 포트와 정책 포트가 어긋난 접속, 시작할 때 비밀번호를 로그에 찍는 앱, 같은 Pod 의 옆 컨테이너가 읽을 수 있는 환경 변수를 다룹니다.',
               'k8s', 'k8s', 29, 90, '🛡️', DOCS, 818)

# 앞 과제가 남긴 것을 모두 치운다(쿼터 pods=12 보호). Pod 가 사라질 때까지 기다린다.
WIPE = sh(r"""rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/lab
@K delete deploy,sts,ds,job,cronjob,svc,networkpolicy,pdb --all --ignore-not-found --wait=false >/dev/null 2>&1
@K delete secret --all --ignore-not-found --wait=false >/dev/null 2>&1
@K delete sa -l lab=s818 --ignore-not-found --wait=false >/dev/null 2>&1
@K patch sa default --type=merge -p '{"automountServiceAccountToken":null}' >/dev/null 2>&1
for x in $(@K get configmap -o name 2>/dev/null | grep -v kube-root-ca.crt); do @K delete "$x" --ignore-not-found --wait=false >/dev/null 2>&1; done
for i in $(seq 1 60); do @K delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; [ -z "$(@K get pod -o name 2>/dev/null)" ] && break; sleep 1; done
""")
TOK = 'T=$(printf %s "$NS" | md5sum | cut -c1-6); '

# ───────────────────────── 1: 필요 없는 API 토큰
S1 = WIPE + sh(r"""
@K apply -f - >/dev/null <<'EOF'
apiVersion: v1
kind: ServiceAccount
metadata: {name: billing, labels: {lab: s818}}
automountServiceAccountToken: false
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: catalog}
spec:
  replicas: 1
  selector: {matchLabels: {app: catalog}}
  template:
    metadata: {labels: {app: catalog}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - {name: app, image: "busybox:1.36", command: ["sh","-c","exec sleep 7200"]}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: invoice}
spec:
  replicas: 1
  selector: {matchLabels: {app: invoice}}
  template:
    metadata: {labels: {app: invoice}}
    spec:
      terminationGracePeriodSeconds: 1
      serviceAccountName: billing
      automountServiceAccountToken: true
      containers:
      - {name: app, image: "busybox:1.36", command: ["sh","-c","exec sleep 7200"]}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: mailer}
spec:
  replicas: 1
  selector: {matchLabels: {app: mailer}}
  template:
    metadata: {labels: {app: mailer}}
    spec:
      terminationGracePeriodSeconds: 1
      serviceAccountName: billing
      automountServiceAccountToken: false
      volumes:
      - name: cloud
        projected:
          sources:
          - serviceAccountToken: {path: cloud-token, expirationSeconds: 3600}
      containers:
      - name: app
        image: busybox:1.36
        command: ["sh","-c","exec sleep 7200"]
        volumeMounts: [{name: cloud, mountPath: /var/run/cloud, readOnly: true}]
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: watcher}
spec:
  replicas: 1
  selector: {matchLabels: {app: watcher}}
  template:
    metadata: {labels: {app: watcher}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - {name: app, image: "busybox:1.36", command: ["sh","-c","exec sleep 7200"]}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: static}
spec:
  replicas: 1
  selector: {matchLabels: {app: static}}
  template:
    metadata: {labels: {app: static}}
    spec:
      terminationGracePeriodSeconds: 1
      serviceAccountName: billing
      containers:
      - {name: app, image: "busybox:1.36", command: ["sh","-c","exec sleep 7200"]}
EOF
for d in catalog invoice mailer watcher static; do @K rollout status deploy/$d --timeout=90s >/dev/null 2>&1; done
true""")
# 앱마다 살아 있는(종료 중이 아닌) Pod 하나를 찾는다
LIVE = sh(r"""live() { @K get pod -l app="$1" --field-selector=status.phase=Running -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.metadata.deletionTimestamp}{"\n"}{end}' 2>/dev/null | awk 'NF==1{print $1}'; }; """)
# 토큰이 들어 있는 모양: 스펙에 서비스 어카운트 토큰 projected 원본이 있거나, 컨테이너 안에 표준 위치 파일이 있다
HASTOK = sh(r"""hastok() { n=$(live "$1" | wc -l); [ "$n" = 1 ] || return 2; p=$(live "$1"); [ -n "$(@K get pod "$p" -o jsonpath='{.spec.volumes[*].projected.sources[*].serviceAccountToken.path}' 2>/dev/null)" ] && return 0; @K exec "$p" -- test -e /var/run/secrets/kubernetes.io/serviceaccount 2>/dev/null && return 0; return 1; }; """)
b.nt('API 를 부르지 않는 앱의 Pod 에도 서비스 어카운트 토큰이 들어 있다',
     'Deployment 다섯 개(`catalog`, `invoice`, `mailer`, `watcher`, `static`) 중 **`watcher` 를 뺀 앱의 Pod 에서 서비스 어카운트 토큰을 없애세요.** 토큰이 **어떤 모양으로든** 들어 있는 Pod 를 직접 열어 찾아야 하고, `watcher` 는 토큰으로 계속 API 에 인증돼야 합니다. Deployment 를 지우고 다시 만들거나 이미지·명령을 바꾸지는 마세요. 고친 뒤 새 Pod 가 모두 Running 이 될 때까지 기다리세요.\n\n'
     '(배경) 보안 점검에서 "API 서버를 부르지 않는 앱의 Pod 에도 서비스 어카운트 토큰이 들어 있다"는 지적을 받았습니다. 쿠버네티스 API 를 실제로 부르는 앱은 `watcher` 하나뿐입니다. 서비스 어카운트 `billing` 에는 이미 `automountServiceAccountToken: false` 가 걸려 있다고 알고 있었는데, 정말 그런지는 확인하지 않았습니다.',
     '의심할 앱은 `catalog`, `invoice`, `mailer` 세 개입니다(`static` 은 이미 깨끗합니다). `watcher` 와 `catalog` 는 같은 서비스 어카운트(`default`)를 쓰므로 계정 쪽 설정을 끄는 방법은 막다른 길입니다. 서비스 어카운트의 설정과 Pod 의 설정 중 어느 쪽이 이기는지 직접 확인하세요. 토큰은 표준 위치에만 있는 것이 아닙니다. Pod 안에서 파일을 찾아보고, Pod 가 쓰는 볼륨 목록도 읽어 보세요.',
     "# 1) 다섯 앱의 Pod 안과 Pod 가 쓰는 볼륨을 확인한다\n"
     "for d in catalog invoice mailer watcher static; do echo \"== $d\"; kubectl exec deploy/$d -- sh -c 'ls /var/run/secrets/kubernetes.io/serviceaccount /var/run/cloud 2>&1 | head -5'; done\n"
     "kubectl get pod -l app=mailer -o jsonpath='{.items[0].spec.volumes}'; echo     # projected 볼륨으로 따로 붙인 토큰(cloud-token)\n"
     "kubectl get deploy invoice -o jsonpath='{.spec.template.spec.automountServiceAccountToken}'; echo     # true: Pod 설정이 서비스 어카운트 설정을 이긴다\n\n"
     "# 2) catalog 는 default 계정이라 자동으로 붙었다. invoice 는 Pod 가 true 로 덮었다. mailer 는 projected 볼륨으로 따로 붙였다\n"
     "kubectl patch deploy catalog --type=merge -p '{\"spec\":{\"template\":{\"spec\":{\"automountServiceAccountToken\":false}}}}'\n"
     "kubectl patch deploy invoice --type=merge -p '{\"spec\":{\"template\":{\"spec\":{\"automountServiceAccountToken\":false}}}}'\n"
     "kubectl patch deploy mailer --type=json -p '[{\"op\":\"remove\",\"path\":\"/spec/template/spec/volumes\"},{\"op\":\"remove\",\"path\":\"/spec/template/spec/containers/0/volumeMounts\"}]'\n\n"
     "# 3) 새 Pod 가 뜰 때까지 기다린 뒤 다시 확인한다 (watcher 는 건드리지 않았다)\n"
     "for d in catalog invoice mailer; do kubectl rollout status deploy/$d --timeout=90s; done\nsleep 3     # 옛 Pod 가 사라질 때까지 잠깐\n"
     "for d in catalog invoice mailer watcher static; do echo \"== $d\"; kubectl exec deploy/$d -- sh -c 'ls /var/run/secrets/kubernetes.io/serviceaccount /var/run/cloud 2>&1 | head -3'; done",
     S1, [chk('API 를 쓰지 않는 네 앱의 Pod 에는 서비스 어카운트 토큰이 어떤 모양으로도 없다',
              LIVE + HASTOK + 'for i in 1 2 3; do bad=0; for a in catalog invoice mailer static; do hastok "$a"; r=$?; [ "$r" = 1 ] || bad=1; done; [ "$bad" = 0 ] && exit 0; sleep 1; done; exit 1'),
          chk('watcher 의 Pod 는 토큰으로 지금도 API 에 인증된다',
              LIVE + sh(r"""p=$(live watcher); [ "$(echo "$p" | wc -l)" = 1 ] && [ -n "$p" ] || exit 1
tok=$(@K exec "$p" -- cat /var/run/secrets/kubernetes.io/serviceaccount/token 2>/dev/null); [ -n "$tok" ] || exit 1
who=$(kubectl --token="$tok" auth whoami -o jsonpath='{.status.userInfo.username}' 2>/dev/null)
[ "$who" = "system:serviceaccount:$NS:default" ]""")),
          chk('Deployment 다섯 개는 그대로이고 이미지와 명령도 바뀌지 않았다',
              sh(r"""[ "$(@K get deploy -o name | wc -l)" = 5 ] || exit 1; @K get sa billing >/dev/null 2>&1 || exit 1
for d in catalog invoice mailer watcher static; do
  [ "$(@K get deploy $d -o jsonpath='{.spec.template.spec.containers[0].image}|{.spec.template.spec.containers[0].command}' 2>/dev/null)" = 'busybox:1.36|["sh","-c","exec sleep 7200"]' ] || exit 1
done""")),
          ])

# ───────────────────────── 2: 보안 수준에 막힌 정기 작업
S2 = WIPE + TOK + sh(r"""
sed "s/@T@/$T/" <<'EOF' | @K apply -f - >/dev/null 2>&1
apiVersion: batch/v1
kind: CronJob
metadata: {name: nightly-sync}
spec:
  schedule: "0 3 * * *"
  jobTemplate:
    spec:
      backoffLimit: 0
      template:
        spec:
          restartPolicy: Never
          terminationGracePeriodSeconds: 1
          volumes: [{name: work, emptyDir: {}}]
          initContainers:
          - name: net-prep
            image: busybox:1.36
            command: ["sh","-c","echo prepared-@T@ > /work/state"]
            securityContext: {capabilities: {add: [NET_BIND_SERVICE, NET_ADMIN]}}
            volumeMounts: [{name: work, mountPath: /work}]
          containers:
          - name: sync
            image: busybox:1.36
            command: ["sh","-c","cat /work/state"]
            securityContext: {privileged: true}
            volumeMounts: [{name: work, mountPath: /work}]
EOF
@K create job sync-manual --from=cronjob/nightly-sync >/dev/null 2>&1
for i in $(seq 1 30); do @K get events --field-selector reason=FailedCreate,involvedObject.name=sync-manual -o name 2>/dev/null | grep -q . && break; sleep 1; done
true""")

b.nt('수동으로 돌린 Job 이 시작도 못 하고 Pod 가 하나도 만들어지지 않는다',
     '고쳐서 `nightly-sync` 가 만든 Job 이 **끝까지 성공**하게 하세요. 준비 단계(init 컨테이너 `net-prep`)는 80번 포트를 열 때 쓰는 권한 `NET_BIND_SERVICE` 를 계속 가져야 하고, 컨테이너 이름·이미지·일정은 그대로 둡니다. 네임스페이스의 설정은 바꿀 수 없습니다. (옛 Job `sync-manual` 은 템플릿을 바꿀 수 없으니 지워도 됩니다. 고친 뒤 CronJob 에서 새 Job 을 만들어 성공까지 확인하세요.)\n\n'
     '(배경) `$NS` 의 CronJob `nightly-sync` 는 새벽 3시에 동기화를 돌려야 하는데 며칠째 결과가 없습니다. 오늘 아침 직접 돌려 본 Job `sync-manual` 은 `0/1` 에서 움직이지 않고, `kubectl get pods` 에도 이 Job 의 Pod 가 **하나도 없습니다**.',
     'Pod 는 없어도 Job 에는 왜 Pod 를 만들지 못했는지가 남습니다. 거부 사유에 이름이 나온 컨테이너와 항목만 고치고, 지켜야 하는 것은 그대로 두세요.',
     "kubectl get job,pod\nkubectl describe job sync-manual | tail -5      # FailedCreate: violates PodSecurity \"baseline:latest\" ... NET_ADMIN ... privileged\n"
     "# 거부 사유 둘: init 컨테이너의 NET_ADMIN 권한, 메인 컨테이너의 privileged. 80번 포트용 NET_BIND_SERVICE 는 허용 목록이라 그대로 둔다\n"
     "kubectl patch cronjob nightly-sync --type=json -p '[{\"op\":\"replace\",\"path\":\"/spec/jobTemplate/spec/template/spec/initContainers/0/securityContext/capabilities/add\",\"value\":[\"NET_BIND_SERVICE\"]}]'     # 고치기 1: init 에서 NET_ADMIN 만 빼기\n"
     "kubectl patch cronjob nightly-sync --type=json -p '[{\"op\":\"replace\",\"path\":\"/spec/jobTemplate/spec/template/spec/containers/0/securityContext/privileged\",\"value\":false}]'     # 고치기 2: 메인의 privileged 끄기\n"
     "kubectl delete job sync-manual\nkubectl create job sync-retry --from=cronjob/nightly-sync\nkubectl wait --for=condition=complete job/sync-retry --timeout=60s\nkubectl logs job/sync-retry",
     S2, [chk('CronJob 으로 새로 만든 Job 의 Pod 가 만들어져 끝까지 성공하고 준비 단계 결과를 이어받는다',
              TOK + sh(r"""trap '@K delete job vrf-run --ignore-not-found --wait=false >/dev/null 2>&1' EXIT
@K delete job vrf-run --ignore-not-found --wait=true --timeout=3s >/dev/null 2>&1
@K create job vrf-run --from=cronjob/nightly-sync >/dev/null 2>&1 || exit 1
s=""; for i in $(seq 1 10); do s=$(@K get job vrf-run -o jsonpath='{.status.succeeded}' 2>/dev/null); [ "$s" = 1 ] && break; sleep 1; done
[ "$s" = 1 ] || exit 1
p=$(@K get pod -l job-name=vrf-run -o jsonpath='{.items[0].metadata.name}' 2>/dev/null); [ -n "$p" ] || exit 1
[ "$(@K logs "$p" 2>/dev/null)" = "prepared-$T" ] || exit 1
[ "$(@K get pod "$p" -o jsonpath='{.status.initContainerStatuses[?(@.name=="net-prep")].state.terminated.exitCode}' 2>/dev/null)" = 0 ]""")),
          chk('준비 단계 컨테이너에는 80번 포트용 권한만 남아 있다',
              sh(r"""[ "$(@K get cronjob nightly-sync -o jsonpath='{.spec.jobTemplate.spec.template.spec.initContainers[?(@.name=="net-prep")].securityContext.capabilities.add}' 2>/dev/null)" = '["NET_BIND_SERVICE"]' ]""")),
          chk('메인 컨테이너는 특권 모드가 아니고 일정과 컨테이너 구성은 그대로다',
              sh(r"""t=.spec.jobTemplate.spec.template.spec
[ "$(@K get cronjob nightly-sync -o jsonpath="{.spec.schedule}|{$t.containers[*].name}|{$t.initContainers[*].name}|{$t.containers[0].image}|{$t.initContainers[0].image}" 2>/dev/null)" = '0 3 * * *|sync|net-prep|busybox:1.36|busybox:1.36' ] || exit 1
[ "$(@K get cronjob nightly-sync -o jsonpath="{$t.containers[0].securityContext.privileged}" 2>/dev/null)" != true ]"""))])

# ───────────────────────── 3·4: 나가는 접속 정책 (실제 접속으로 채점)
# 로컬 k3d(k3s 내장 정책 컨트롤러)가 egress 정책을 집행하는 것을 측정했다: 정책을 만들면 바로 이름 조회와 접속이 막힌다.
def NPPODS(port, back):
    """back(백엔드 Pod 이름)·other·client Pod 와 Service 를 만든다. 응답 본문에 실행마다 다른 토큰을 넣는다."""
    return sh(r"""
sed -e "s/@T@/$T/g" -e "s/@PORT@/""" + str(port) + r"""/g" <<'EOF' | @K apply -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: """ + back + r""", labels: {app: """ + back + r"""}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: web
    image: busybox:1.36
    command: ["sh","-c","mkdir -p /www; echo """ + back + r"""-ok-@T@ > /www/index.html; exec httpd -f -p @PORT@ -h /www"]
---
apiVersion: v1
kind: Pod
metadata: {name: other, labels: {app: other}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: web
    image: busybox:1.36
    command: ["sh","-c","mkdir -p /www; echo other-ok-@T@ > /www/index.html; exec httpd -f -p @PORT@ -h /www"]
---
apiVersion: v1
kind: Pod
metadata: {name: client, labels: {app: client}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: c
    image: busybox:1.36
    command: ["sh","-c","exec sleep 7200"]
---
apiVersion: v1
kind: Service
metadata: {name: """ + back + r"""}
spec: {selector: {app: """ + back + r"""}, ports: [{port: 80, targetPort: @PORT@}]}
---
apiVersion: v1
kind: Service
metadata: {name: other}
spec: {selector: {app: other}, ports: [{port: 80, targetPort: @PORT@}]}
EOF
@K wait --for=condition=Ready pod --all --timeout=90s >/dev/null 2>&1
""")
DNS_OK = 'kubernetes.io/metadata.name: kube-system'
def NPPOL(back, dnslabel, port):
    return sh(r"""
@K apply -f - >/dev/null <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: client-egress}
spec:
  podSelector: {matchLabels: {app: client}}
  policyTypes: [Egress]
  egress:
  - to: [{podSelector: {matchLabels: {app: @BACK@}}}]
    ports: [{protocol: TCP, port: @PPORT@}]
  - to: [{namespaceSelector: {matchLabels: {@DNS@}}}]
    ports: [{protocol: UDP, port: 53}, {protocol: TCP, port: 53}]
EOF
""").replace('@DNS@', dnslabel).replace('@PPORT@', str(port)).replace('@BACK@', back)
# 막혀 있어야 하는 other: 이름으로도 Pod 주소로도 응답이 오면 안 된다
OTHER_BLOCKED = sh(r"""oip=$(@K get pod other -o jsonpath='{.status.podIP}' 2>/dev/null); [ -n "$oip" ] || exit 1
for u in "http://other" "http://$oip:@PORT@"; do o=$(@K exec client -- timeout 5 wget -T 3 -qO- "$u" 2>/dev/null); [ "$o" = "other-ok-$T" ] && exit 1; done
exit 0""")

S3 = WIPE + TOK + NPPODS(80, 'backend') + NPPOL('backend', 'name: kube-system', 80) + sh(r"""
for i in $(seq 1 20); do @K exec client -- timeout 3 nslookup backend."$NS".svc.cluster.local >/dev/null 2>&1 || break; sleep 1; done
true""")
b.nt('이름 조회를 허용했다는 접속 정책을 걸었는데 앱이 서비스 이름을 풀지 못한다',
     '고쳐서 `client` 가 **이름으로** `backend` 에 접속해 응답을 받게 하세요. 같은 네임스페이스의 `other` 로는 이름으로도 Pod 주소로도 **계속 접속이 막혀** 있어야 합니다. (`kubectl exec client -- wget -T 3 -qO- http://backend` 로 확인할 수 있습니다.)\n\n'
     '(배경) `$NS` 의 Pod `client` 가 Service `backend` 를 이름으로 불러 쓰는데, 나가는 접속을 제한하는 정책 `client-egress` 를 건 뒤로 `wget http://backend` 가 `bad address` 로 실패합니다. 정책 작성자는 "`backend` 로 가는 80번 포트와 이름 조회(DNS) 용 53번 포트를 열어 두었다"고 합니다.',
     '조회가 실패하는 곳과 접속이 실패하는 곳을 가려 보세요. 정책이 "누구에게" 나가는 것을 허용하는지, 그 대상이 실제로 존재하는지는 정책을 읽고 대상 쪽 오브젝트를 살펴야 알 수 있습니다.',
     "# 처음 nslookup 과 wget 이 실패하는 것은 정상이다(증상을 확인하는 단계)\n"
     "kubectl exec client -- timeout 4 nslookup backend.$NS.svc.cluster.local     # 응답이 없다\n"
     "BIP=$(kubectl get pod backend -o jsonpath='{.status.podIP}'); kubectl exec client -- wget -T 3 -qO- http://$BIP     # 주소로는 접속된다: 이름 조회만 막혔다\n"
     "kubectl get networkpolicy client-egress -o jsonpath='{.spec.egress[1].to}'; echo     # kube-system 네임스페이스를 name=kube-system 라벨로 고른다\n"
     "kubectl get ns kube-system --show-labels     # 실제 라벨은 kubernetes.io/metadata.name=kube-system 뿐이라 아무것도 선택되지 않는다\n"
     "kubectl patch networkpolicy client-egress --type=json -p '[{\"op\":\"replace\",\"path\":\"/spec/egress/1/to/0/namespaceSelector/matchLabels\",\"value\":{\"kubernetes.io/metadata.name\":\"kube-system\"}}]'\n"
     "sleep 3     # 정책이 적용될 때까지 잠깐 기다린다\n"
     "kubectl exec client -- wget -T 3 -qO- http://backend",
     S3, [chk('client 가 서비스 이름으로 backend 에 접속해 응답을 받는다',
              TOK + sh(r"""[ "$(@K exec client -- timeout 6 wget -T 4 -qO- http://backend 2>/dev/null)" = "backend-ok-$T" ]""")),
          chk('같은 네임스페이스의 other 로는 이름으로도 Pod 주소로도 접속되지 않는다',
              TOK + OTHER_BLOCKED.replace('@PORT@', '80'))])

S4 = WIPE + TOK + NPPODS(8080, 'api') + NPPOL('api', DNS_OK, 80) + sh(r"""
for i in $(seq 1 20); do @K exec client -- timeout 3 wget -T 2 -qO- http://api >/dev/null 2>&1 || break; sleep 1; done
true""")
b.nt('Service 포트 80 을 열어 줬는데 나가는 접속 정책 때문에 api 에 접속하지 못한다',
     '`$NS` 의 Pod `client` 가 Service `api`(포트 80)를 부르는데, 나가는 접속을 제한하는 정책 `client-egress` 를 건 뒤로 `kubectl exec client -- wget -T 3 -qO- http://api` 가 `Connection refused` 로 실패합니다. 이름 조회는 되고, 정책에는 `api` Pod 로 가는 **TCP 80** 이 열려 있습니다.\n\n'
     '고쳐서 `client` 가 `api` 에 접속해 응답을 받게 하세요. 같은 네임스페이스의 `other` 로는 이름으로도 Pod 주소로도 **계속 접속이 막혀** 있어야 합니다. Service `api` 와 Pod `api` 는 그대로 두세요.',
     'Service 가 받는 포트와 실제 Pod 가 듣는 포트가 같은지 확인해 보세요. 정책은 접속이 목적지 Pod 에 닿을 때의 주소를 기준으로 판단합니다.',
     "# 처음 wget 이 실패하는 것은 정상이다(증상을 확인하는 단계)\n"
     "kubectl exec client -- wget -T 3 -qO- http://api\n"
     "kubectl get svc api -o wide                         # PORT 80 이지만\nkubectl get endpointslice -l kubernetes.io/service-name=api     # 엔드포인트는 8080 이다 (Service 의 targetPort)\n"
     "kubectl patch networkpolicy client-egress --type=json -p '[{\"op\":\"replace\",\"path\":\"/spec/egress/0/ports/0/port\",\"value\":8080}]'\n"
     "sleep 2     # 정책이 적용될 때까지 잠깐 기다린다\n"
     "kubectl exec client -- wget -T 3 -qO- http://api\n\n"
     "# 정책은 목적지 Pod 가 실제로 받는 포트(targetPort)로 판단한다. Service 의 port 80 이 아니라 Pod 포트 8080 을 열어야 한다",
     S4, [chk('client 가 서비스 이름으로 api 에 접속해 응답을 받는다',
              TOK + sh(r"""[ "$(@K exec client -- timeout 6 wget -T 4 -qO- http://api 2>/dev/null)" = "api-ok-$T" ]""")),
          chk('같은 네임스페이스의 other 로는 이름으로도 Pod 주소로도 접속되지 않는다',
              TOK + OTHER_BLOCKED.replace('@PORT@', '8080')),
          chk('Service api 와 Pod api 는 그대로다',
              sh(r"""[ "$(@K get svc api -o jsonpath='{.spec.ports[0].port}/{.spec.ports[0].targetPort}/{.spec.selector.app}' 2>/dev/null)" = 80/8080/api ] || exit 1
@K get pod api -o jsonpath='{.spec.containers[0].command[2]}' 2>/dev/null | grep -q 'httpd -f -p 8080'"""))])

# ───────────────────────── 5: 로그에 찍히는 비밀번호
S5 = WIPE + TOK + sh(r"""
@K create secret generic db-cred --from-literal=DB_USER=svc-report --from-literal=DB_PASSWORD="pw-$T" >/dev/null
H=$(printf %s "pw-$T" | md5sum | cut -c1-32)
sed "s/@H@/$H/" <<'EOF' | @K apply -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: reports}
spec:
  replicas: 1
  selector: {matchLabels: {app: reports}}
  template:
    metadata: {labels: {app: reports}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        envFrom: [{secretRef: {name: db-cred}}]
        command:
        - sh
        - -c
        - |
          if [ -n "$DB_PASSWORD_FILE" ]; then PW=$(cat "$DB_PASSWORD_FILE"); else PW=$DB_PASSWORD; fi
          echo "startup environment:"
          env | sort
          if [ "$(printf %s "$PW" | md5sum | cut -c1-32)" = "@H@" ]; then echo "auth ok"; else echo "auth failed"; fi
          exec sleep 7200
EOF
@K rollout status deploy/reports --timeout=90s >/dev/null 2>&1
true""")
b.nt('시작할 때 환경을 통째로 로그에 남기는 앱 때문에 비밀번호가 로그에 평문으로 쌓인다',
     '비밀번호가 새 Pod 의 **로그와 환경 변수 어디에도, Deployment 정의 안에도** 드러나지 않게 하면서 앱은 계속 `auth ok` 를 찍게 하세요. Secret 의 값과 앱의 명령은 바꾸지 않습니다. 고친 뒤 새 Pod 가 Running 이 될 때까지 기다리세요.\n\n'
     '(배경) Deployment `reports`(Pod 1개)는 Secret `db-cred` 를 `envFrom` 으로 받아 DB 에 로그인합니다. 이 앱은 시작할 때 환경 변수를 `env` 로 통째로 찍는 습관이 있어서, 로그 수집기에 비밀번호가 평문으로 쌓이고 있다는 지적을 받았습니다. 앱 코드는 고칠 수 없습니다. 앱 문서에는 "환경 변수 `DB_PASSWORD_FILE` 에 파일 경로를 주면 그 파일에서 비밀번호를 읽는다"고 적혀 있습니다.',
     '앱이 값을 어디서 읽는지 정할 수 있다면, 비밀번호를 환경 변수가 아닌 다른 길로 전달할 수 있습니다. Secret 을 파일로 붙이는 볼륨을 쓰면 값이 프로세스의 환경에 남지 않습니다.',
     "kubectl logs deploy/reports | head -12                  # DB_PASSWORD=pw-… 가 그대로 찍힌다\n"
     "kubectl exec deploy/reports -- sh -c 'tr \"\\0\" \"\\n\" < /proc/1/environ | grep DB_'\n"
     "# 환경 변수로 받던 envFrom 을 빼고, Secret 을 파일로 붙인 뒤 앱이 그 파일을 읽게 한다 (JSON 패치 파일 하나에 네 단계)\n"
     "cat > /tmp/fix.json <<'EOF'\n"
     "[\n"
     "  {\"op\": \"remove\", \"path\": \"/spec/template/spec/containers/0/envFrom\"},\n"
     "  {\"op\": \"add\", \"path\": \"/spec/template/spec/volumes\", \"value\": [{\"name\": \"cred\", \"secret\": {\"secretName\": \"db-cred\"}}]},\n"
     "  {\"op\": \"add\", \"path\": \"/spec/template/spec/containers/0/volumeMounts\", \"value\": [{\"name\": \"cred\", \"mountPath\": \"/etc/db\", \"readOnly\": true}]},\n"
     "  {\"op\": \"add\", \"path\": \"/spec/template/spec/containers/0/env\", \"value\": [{\"name\": \"DB_PASSWORD_FILE\", \"value\": \"/etc/db/DB_PASSWORD\"}]}\n"
     "]\n"
     "EOF\n"
     "# 1) envFrom 제거  2) Secret 볼륨 추가  3) /etc/db 에 마운트  4) 앱이 읽을 파일 경로를 환경 변수로 전달\n"
     "kubectl patch deploy reports --type=json --patch-file /tmp/fix.json\n"
     "kubectl rollout status deploy/reports --timeout=90s\n"
     "P=$(kubectl get pod -l app=reports --sort-by=.metadata.creationTimestamp -o name | tail -1)     # 가장 나중에 만든 Pod\n"
     "kubectl logs $P | grep -c 'pw-'      # 0\nkubectl logs $P | tail -2             # auth ok\n\n"
     "# 옛 로그에 이미 찍힌 값은 유출된 것으로 보고, 실제 상황에서는 비밀번호도 바꿔야 한다(이 과제는 값을 바꾸지 않는다)",
     S5, [chk('새 Pod 의 로그에 auth ok 가 있고 비밀번호는 한 번도 찍히지 않는다',
              TOK + LIVE.replace('"$1"', '"$1"') + sh(r"""for i in 1 2 3 4; do n=$(live reports | wc -l); [ "$n" = 1 ] && break; sleep 1; done; [ "$n" = 1 ] || exit 1
p=$(live reports); l=$(@K logs "$p" 2>/dev/null); echo "$l" | grep -qx 'auth ok' || exit 1
echo "$l" | grep -q "pw-$T" && exit 1
exit 0""")),
          chk('프로세스의 환경 변수에도 비밀번호가 없다',
              TOK + LIVE + sh(r"""p=$(live reports); [ "$(echo "$p" | wc -l)" = 1 ] && [ -n "$p" ] || exit 1
env=$(@K exec "$p" -- sh -c 'tr "\0" "\n" < /proc/1/environ' 2>/dev/null); [ -n "$env" ] || exit 1
echo "$env" | grep -q "pw-$T" && exit 1
exit 0""")),
          chk('Deployment·Pod·ConfigMap 정의 어디에도 비밀번호 값이 적혀 있지 않다',
              TOK + sh(r"""out=$(@K get deploy,pod,configmap,replicaset -o yaml 2>/dev/null); [ -n "$out" ] || exit 1
echo "$out" | grep -q "pw-$T" && exit 1
exit 0""")),
          chk('Secret 의 값과 앱의 명령은 그대로다',
              TOK + sh(r"""v=$(@K get secret db-cred -o go-template='{{index .data "DB_PASSWORD"}}' 2>/dev/null | base64 -d 2>/dev/null); [ "$v" = "pw-$T" ] || exit 1
H=$(printf %s "pw-$T" | md5sum | cut -c1-32)
c=$(@K get deploy reports -o jsonpath='{.spec.template.spec.containers[0].command[2]}' 2>/dev/null)
echo "$c" | grep -qF "$H" && echo "$c" | grep -qF 'env | sort' && echo "$c" | grep -qF 'DB_PASSWORD_FILE'"""))])

# ───────────────────────── 6: 옆 컨테이너가 읽는 비밀
S6 = WIPE + TOK + sh(r"""
@K create secret generic pay-key --from-literal=API_KEY="key-$T" >/dev/null
@K apply -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: payments}
spec:
  replicas: 1
  selector: {matchLabels: {app: payments}}
  template:
    metadata: {labels: {app: payments}}
    spec:
      terminationGracePeriodSeconds: 1
      shareProcessNamespace: true
      volumes: [{name: logs, emptyDir: {}}]
      containers:
      - name: app
        image: busybox:1.36
        env: [{name: API_KEY, valueFrom: {secretKeyRef: {name: pay-key, key: API_KEY}}}]
        command: ["sh","-c","while :; do echo request ok >> /var/log/app/app.log; sleep 2; done"]
        volumeMounts: [{name: logs, mountPath: /var/log/app}]
      - name: log-shipper
        image: busybox:1.36
        command: ["sh","-c","touch /var/log/app/app.log; exec tail -F /var/log/app/app.log"]
        volumeMounts: [{name: logs, mountPath: /var/log/app, readOnly: true}]
EOF
@K rollout status deploy/payments --timeout=90s >/dev/null 2>&1
true""")
b.nt('보안 점검에서 로그 수집 컨테이너가 앱 컨테이너의 비밀 값을 읽을 수 있다는 지적을 받았다',
     'Deployment `payments` 의 Pod 에는 컨테이너가 둘 있습니다. `app` 은 결제 API 키를 환경 변수 `API_KEY`(Secret `pay-key`)로 받아 쓰고, `log-shipper` 는 `app` 이 남기는 로그 파일을 읽어 내보내는 로그 수집용 사이드카입니다. 보안 점검에서 "`log-shipper` 안에서 `app` 의 API 키를 읽을 수 있다"는 지적을 받았습니다.\n\n'
     '`log-shipper` 안에서 `app` 의 API 키를 읽을 수 없게 하세요. `app` 은 키를 계속 받아야 하고, `log-shipper` 는 계속 `app` 의 로그를 내보내야 합니다. 컨테이너를 없애거나 합치지 마세요. 고친 뒤 새 Pod 가 Running 이 될 때까지 기다리세요.',
     '`log-shipper` 안에서 다른 프로세스가 보이는지부터 확인해 보세요. 같은 Pod 의 컨테이너끼리 무엇이 공유되고 있는지는 Pod 정의에서 읽을 수 있습니다.',
     "kubectl exec deploy/payments -c log-shipper -- sh -c 'cat /proc/[0-9]*/environ 2>/dev/null | tr \"\\0\" \"\\n\" | grep API_KEY'     # 옆 컨테이너의 키가 읽힌다\n"
     "kubectl exec deploy/payments -c log-shipper -- ps | head          # app 의 프로세스가 보인다\n"
     "kubectl get deploy payments -o jsonpath='{.spec.template.spec.shareProcessNamespace}'; echo     # true: 컨테이너끼리 프로세스 목록을 공유한다\n"
     "kubectl patch deploy payments --type=merge -p '{\"spec\":{\"template\":{\"spec\":{\"shareProcessNamespace\":false}}}}'\n"
     "kubectl rollout status deploy/payments --timeout=90s\nsleep 3     # 옛 Pod 가 사라질 때까지 잠깐\n"
     "kubectl exec deploy/payments -c log-shipper -- sh -c 'cat /proc/[0-9]*/environ 2>/dev/null | tr \"\\0\" \"\\n\" | grep API_KEY' || echo 읽히지 않는다\n"
     "kubectl logs deploy/payments -c log-shipper --tail=2     # 로그는 계속 나간다",
     S6, [chk('log-shipper 안에서는 app 의 API 키를 읽을 수 없다',
              TOK + LIVE + sh(r"""for i in 1 2 3 4; do n=$(live payments | wc -l); [ "$n" = 1 ] && break; sleep 1; done; [ "$n" = 1 ] || exit 1
p=$(live payments)
@K exec "$p" -c log-shipper -- true >/dev/null 2>&1 || exit 1
o=$(@K exec "$p" -c log-shipper -- sh -c 'cat /proc/[0-9]*/environ 2>/dev/null | tr "\0" "\n"' 2>/dev/null)
echo "$o" | grep -q "key-$T" && exit 1
exit 0""")),
          chk('app 은 여전히 Secret 의 API 키를 받아 쓰고 log-shipper 는 app 의 로그를 내보낸다',
              TOK + LIVE + sh(r"""p=$(live payments); [ "$(echo "$p" | wc -l)" = 1 ] && [ -n "$p" ] || exit 1
[ "$(@K exec "$p" -c app -- sh -c 'echo $API_KEY' 2>/dev/null)" = "key-$T" ] || exit 1
@K logs "$p" -c log-shipper --tail=5 2>/dev/null | grep -qx 'request ok'""")),
          chk('두 컨테이너가 모두 떠 있고 Secret 은 그대로다',
              TOK + LIVE + sh(r"""p=$(live payments); [ "$(echo "$p" | wc -l)" = 1 ] && [ -n "$p" ] || exit 1
[ "$(@K get pod "$p" -o jsonpath='{.spec.containers[*].name}|{.status.containerStatuses[*].ready}' 2>/dev/null)" = 'app log-shipper|true true' ] || exit 1
v=$(@K get secret pay-key -o go-template='{{index .data "API_KEY"}}' 2>/dev/null | base64 -d 2>/dev/null); [ "$v" = "key-$T" ]"""))])

b.choice('다른 네임스페이스의 서비스 어카운트인 척 권한을 물으면',
         '`edit` 역할을 가진 학습자 계정으로 `kubectl auth can-i get pods --as=system:serviceaccount:kube-system:default` 를 실행했습니다. (같은 방식으로 내 네임스페이스의 `default` 계정을 물으면 `no` 가 나옵니다.) 어떻게 될까요?',
         '`--as` 로 다른 계정인 척하는 것도 그 자체로 허락받아야 하는 동작입니다. 허락의 범위가 어디까지인지 오류 메시지의 네임스페이스를 읽어 보세요.',
         ['`no` 가 나온다. kube-system 의 계정은 Pod 를 읽을 수 없다는 답이다', '`yes` 가 나온다. edit 역할은 어느 계정이든 가장할 수 있다', 'Forbidden 오류가 난다. 그 계정을 가장할 권한이 내게 없다', '아무 출력 없이 종료 코드만 1 로 끝난다. 가장은 조용히 무시된다'], 2,
         '`--as` 는 요청을 다른 계정의 이름으로 보내는 것(impersonation)이고, 이것도 `impersonate` 권한이 있어야 합니다. 이 클러스터에서 측정하면 `edit` 역할은 **자기 네임스페이스의 서비스 어카운트**만 가장할 수 있어서, 내 네임스페이스의 계정은 `yes`/`no` 로 답이 나오지만 kube-system 의 계정은 `cannot impersonate resource "serviceaccounts" ... in the namespace "kube-system"` 오류가 납니다. 사용자(`alice`)나 그룹도 마찬가지로 거부됩니다. `no` 는 권한 시험이 이루어진 뒤의 답이고, 가장이 조용히 무시되는 일은 없습니다.')
b.fill('Pod 안의 프로세스가 받은 환경 변수를 파일로 읽기', 'Pod 안에서 첫 프로세스(PID 1)가 시작할 때 받은 환경 변수는 `/proc` 아래 파일에 `이름=값` 이 `\\0`(널 문자)로 이어진 채 들어 있습니다. 비밀 값이 환경에 남아 있는지 확인하는 명령을 완성하세요.', '`/proc/1/` 아래 파일 가운데 프로세스가 시작할 때 받은 환경을 담은 것을 고르세요.',
       "kubectl exec POD -- sh -c 'tr \"\\0\" \"\\n\" < /proc/1/{0}'", ['environ', 'cmdline', 'status', 'mountinfo'], [0],
       '`environ` 이 프로세스가 시작할 때 받은 환경 변수입니다. `cmdline` 은 실행할 때 준 인자(여기에 비밀번호를 넣어도 `ps` 에 보입니다), `status` 는 사용자 번호·권한 같은 상태, `mountinfo` 는 마운트 목록입니다. 같은 사용자의 프로세스끼리는 서로의 `environ` 을 읽을 수 있어서, 프로세스 공간을 공유하는 컨테이너끼리는 비밀이 새어 나갈 수 있습니다.')
b.order('Pod 를 만들겠다는 요청이 API 서버에서 거치는 순서',
        '`kubectl apply` 로 Pod 를 만들겠다는 요청 하나가 API 서버 안에서 처리되는 다섯 단계를 처음부터 끝까지 순서대로 놓으세요. 요청한 사람이 누구인지 모르면 권한을 물을 수 없습니다. 권한이 없는 요청은 어떤 값도 바뀌기 전에 거부됩니다. 기본값을 채우고 고치는 단계는, 최종 내용을 검사하는 단계보다 앞서야 검사가 고친 뒤의 값을 봅니다. 검사를 통과한 것만 기록됩니다.',
        '각 단계가 앞 단계의 결과를 필요로 하는지만 생각하세요.',
        ['권한 확인: 이 사용자가 Pod 를 만들 수 있는가 (RBAC)', '인증: 요청한 사람이 누구인지 확인', '검증 어드미션: 보안 수준·쿼터 같은 규칙을 검사', '변경 어드미션: 기본값을 채우고 값을 덧붙이기', '저장소(etcd)에 기록'], [1, 0, 3, 2, 4],
        '인증(누구인지) → 권한 확인(RBAC, 거부되면 403) → 변경 어드미션(기본값 채우기, 서비스 어카운트 토큰 볼륨 붙이기 같은 일) → 검증 어드미션(Pod Security 와 쿼터가 여기서 거부) → 저장 순서입니다. 그래서 "토큰이 없다"는 401, "권한이 없다"는 403 이고 보안 수준에 걸린 Pod 는 권한과 상관없이 `violates PodSecurity` 로 거부되며, 거부된 Pod 는 저장되지 않아 Pod 목록에 나타나지 않고 이유는 거부 메시지(컨트롤러가 만들 때는 이벤트)에만 남습니다.')

b.advanced = True

if __name__ == '__main__':
    preview(b)
