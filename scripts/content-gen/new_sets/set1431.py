import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1431: k8s 단원 7(워크로드와 설정) 실습 전용 — Job·CronJob·Deployment·Pod 를 다루는 일상 작업 다섯 개. 퀴즈 없음.
# 뒤에 둘 세트: 134(Deployment 업데이트, Job, 상태 읽기 한 줄씩 1/2, display_order 66).
# 비교한 세트: 단원 7 전체(22·12·487·645·666·682·694·712·735·791·819), 같은 도구를 쓰는 다른 단원
#   233·653·671·725(Job 만들기·병렬 수 올리기·칸별 실패·종료 기다리기), 493·178·301(backoffLimit·TTL·deadline), 499:2(CronJob 시간대),
#   819·791(create job --from=cronjob 의 겹침·조사), 22:4·497:6(CronJob suspend·patch), 339:2·713:4(Pod 이미지를 직접 바꾸기),
#   948:3(주인 없는 Pod 가려내기), 666:1·2(Pod 빼내기·ReplicaSet 입양), 492(--field-selector 로 Pod 지우기), 653:9(completionTime fill).
# 겹치지 않게 고른 것:
#  1 실패로 끝난 Job 만 지우기. 성공한 것과 아직 도는 것은 남긴다. `--field-selector status.successful=0` 은 도는 Job 까지 고른다(측정, v1.36).
#    492 는 Pod 의 phase 로 지우기, 805 는 Pod 상태 가르기라 Job 의 상태로 고르는 각도는 없다.
#  2 배치 Job 넷 중 가장 오래 걸린 것과 걸린 초 읽기(DURATION 열 또는 startTime·completionTime). 653:9 는 fill 문제뿐이다.
#  3 CronJob 의 이미지 바꾸기(set image cronjob 은 어느 세트에도 없다) + 밤까지 기다리지 않고 그 CronJob 으로 한 번 돌려 로그 남기기.
#    819·791 의 create job --from 은 겹침·조사 상황이고, 여기는 이미지 교체 뒤 확인이다.
#  4 Deployment 의 Pod 셋 중 하나만 누군가 이미지를 직접 바꿔 다른 버전으로 돈다: 찾아서 Deployment 와 맞추기(713:4 는 바꾸는 쪽, 이 문제는 찾고 되돌리는 쪽).
#  5 멈춰 있던 CronJob 의 빠진 날짜를 날짜마다 RUN_DATE 를 넣은 Job 으로 메우기(백필). create job --from 출력을 set env --local 로 고쳐 만든다.
#    819·791·497 의 create job --from 은 겹침·조사·한 번 돌리기이고, 날짜별 환경 변수를 넣는 백필은 없다.
#    (2026-12-22 손질) 처음 5번은 '손으로 띄운 Pod 를 Deployment 로 옮기기' 였으나 형제 세트 1426:2 와 같은 문제(이름까지 legacy)라 바꿨다.
#    4번은 Pod 의 이미지를 직접 되돌리는 풀이도 맞으므로 Pod 를 지웠는지가 아니라 돌고 있는 이미지(status)로 채점한다.
# 값은 실행마다 무작위(어느 Job 이 실패할지, 배치 시간, 바뀐 Pod, 빠진 날짜)이고 기대값은 /var/tmp/.lab1431_* 에 남긴다. 채점은 컨트롤러가 정하는 값(status, 소유자)과 그 기대값을 본다.
# 이미지: busybox:1.36, nginx:1.26-alpine, nginx:1.27-alpine (quest-images.txt). 모든 Pod 는 terminationGracePeriodSeconds 1, 작은 requests·limits.
# 측정(k3s v1.36.2, kubectl v1.36.2): kubectl get jobs 에 STATUS(Complete·Failed·Running)·DURATION 열이 있다. set env --from=secret 등은 1432.
#   set image cronjob/이름 컨테이너=이미지 가 jobTemplate 을 바꾼다. create job --from=cronjob 로 만든 Job 은 CronJob 을 주인으로 갖는다.
#   create job --from=cronjob --dry-run=client -o yaml | set env --local -f - K=V -o yaml | apply -f - 가 학습자 권한으로 된다(주인도 CronJob).
# 운영 kubectl·k3s 는 버전이 다를 수 있어 채점은 STATUS 열 모양에 기대지 않고 jsonpath 로 본다.

DOCS = [{"title": "Job", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"},
        {"title": "CronJob", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/"},
        {"title": "Deployment", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"}]

b = SetBuilder(1431, '워크로드 일상 손연습: 실패한 Job 만 치우기, 가장 오래 걸린 배치, CronJob 이미지 바꿔 한 번 돌리기, 혼자 다른 이미지인 Pod, 멈춰 있던 CronJob 의 빠진 날짜 메우기',
               'Job·CronJob·Deployment 를 맡으면 날마다 하게 되는 작은 일 다섯 가지를 직접 해 봅니다. 실패한 배치만 골라 치우고, 가장 느린 배치를 찾고, CronJob 의 이미지를 바꿔 바로 한 번 돌려 보고, 혼자 다른 버전으로 도는 Pod 를 찾아 바로잡고, 멈춰 있던 CronJob 이 빠뜨린 날짜의 보고서를 날짜마다 한 번씩 돌립니다.',
               'k8s', 'k8s', 7, 66, '🔄', DOCS, 1431)
b.use_case = '배치 작업과 Deployment 를 운영할 때 실패한 Job 정리, 느린 배치 찾기, CronJob 이미지 교체 확인, 버전이 어긋난 Pod 바로잡기, 멈춰 있던 정기 작업의 빠진 날짜 메우기를 명령 몇 줄로 해낼 수 있어요.'

N = '-n "$NS"'
RES = '{requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 64Mi}}'
CLEAN = ("rm -f /tmp/*.txt /tmp/*.yaml /tmp/*.log /var/tmp/.lab1431_*; "
         "kubectl delete cronjob,deploy,job,pod --all " + N + " --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; true")

# Job 하나 만들기: mkjob 이름 "명령"
MKJOB = """
mkjob() {
cat <<EOF | kubectl create """ + N + """ -f - >/dev/null
apiVersion: batch/v1
kind: Job
metadata: {name: $1}
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      terminationGracePeriodSeconds: 1
      containers:
      - name: etl
        image: busybox:1.36
        command: ["sh", "-c", "$2"]
        resources: """ + RES + """
EOF
}
"""

# ---------- 1. 실패로 끝난 Job 만 지우기 ----------
JOBS = CLEAN + MKJOB + """
set -- $(printf 'etl-orders\\netl-users\\netl-items\\netl-payments\\netl-coupons\\netl-reviews\\n' | shuf)
mkjob $1 "echo start; sleep 1; echo source table locked >&2; exit 2"
mkjob $2 "echo start; sleep 1; echo disk quota exceeded >&2; exit 3"
mkjob $3 "echo start; exec sleep 7200"
mkjob $4 "echo start; sleep 1; echo done"
mkjob $5 "echo start; sleep 1; echo done"
mkjob $6 "echo start; sleep 1; echo done"
for i in $(seq 1 90); do
  f=$(kubectl get jobs """ + N + """ -o jsonpath='{range .items[*]}{.status.conditions[?(@.type=="Failed")].status}{.status.conditions[?(@.type=="Complete")].status}{"\\n"}{end}' 2>/dev/null | grep -c True)
  a=$(kubectl get job $3 """ + N + """ -o jsonpath='{.status.ready}' 2>/dev/null)
  [ "$f" = 5 ] && [ "$a" = 1 ] && break; sleep 1
done
for j in $1 $2; do echo "$j $(kubectl get job $j """ + N + """ -o jsonpath='{.metadata.uid}')"; done > /var/tmp/.lab1431_1_failed
for j in $3 $4 $5 $6; do echo "$j $(kubectl get job $j """ + N + """ -o jsonpath='{.metadata.uid}')"; done > /var/tmp/.lab1431_1_keep
echo $3 > /var/tmp/.lab1431_1_running"""
b.nt('실패로 끝난 Job 만 골라 치우기',
     '밤새 돈 `etl-` 배치 Job 여섯 개가 남아 있습니다. 그중 **실패로 끝난 Job 만** 지우세요. 실패한 Job 은 다시 돌리기 전에 지워 두는 것이 팀 규칙입니다.\n\n'
     '**성공한 Job 과 아직 돌고 있는 Job 은 남겨 두어야** 합니다. 돌고 있는 Job 은 아직 성공한 횟수가 0 이라, "성공 횟수가 0 인 Job" 으로 고르면 함께 걸립니다. 먼저 목록을 보고 Job 마다 상태를 확인하세요.',
     '`kubectl get jobs` 의 STATUS 열(또는 `-o jsonpath` 로 읽은 `.status.conditions`)에서 실패한 Job 을 찾습니다. 지울 때는 `kubectl delete job 이름 ...` 처럼 이름을 적어 지웁니다.',
     "kubectl get jobs\n"
     "kubectl get jobs -o jsonpath='{range .items[*]}{.metadata.name} {.status.conditions[?(@.type==\"Failed\")].status}{\"\\n\"}{end}'\n"
     "kubectl delete job $(kubectl get jobs -o jsonpath='{range .items[*]}{.metadata.name} {.status.conditions[?(@.type==\"Failed\")].status}{\"\\n\"}{end}' | awk '$2==\"True\"{print $1}')\n"
     "kubectl get jobs",
     JOBS,
     [chk('실패로 끝난 Job 이 남아 있지 않다',
          '[ -s /var/tmp/.lab1431_1_failed ] || exit 1; while read j u; do kubectl get job "$j" ' + N + ' >/dev/null 2>&1 && exit 1; done < /var/tmp/.lab1431_1_failed; exit 0'),
      chk('성공한 Job 과 돌고 있는 Job 은 그대로 남아 있다',
          '[ -s /var/tmp/.lab1431_1_keep ] || exit 1; while read j u; do [ "$(kubectl get job "$j" ' + N + ' -o jsonpath=\'{.metadata.uid}\' 2>/dev/null)" = "$u" ] || exit 1; done < /var/tmp/.lab1431_1_keep; exit 0'),
      chk('돌고 있던 Job 이 아직 돌고 있다',
          'j=$(cat /var/tmp/.lab1431_1_running 2>/dev/null); [ -n "$j" ] && [ "$(kubectl get job "$j" ' + N + ' -o jsonpath=\'{.status.active}\' 2>/dev/null)" = 1 ]')])

# ---------- 2. 가장 오래 걸린 배치 ----------
SLOW = CLEAN + MKJOB + """
set -- $(printf '2\\n7\\n12\\n17\\n' | shuf)
mkjob rep-daily "echo start; sleep $1; echo done"
mkjob rep-weekly "echo start; sleep $2; echo done"
mkjob rep-sales "echo start; sleep $3; echo done"
mkjob rep-stock "echo start; sleep $4; echo done"
for i in $(seq 1 90); do
  [ "$(kubectl get jobs """ + N + """ -o jsonpath='{range .items[*]}{.status.succeeded}{"\\n"}{end}' 2>/dev/null | grep -c '^1$')" = 4 ] && break; sleep 1
done
ts() { date -u -D '%Y-%m-%dT%H:%M:%SZ' -d "$1" +%s; }
kubectl get jobs """ + N + """ -o jsonpath='{range .items[*]}{.metadata.name} {.status.startTime} {.status.completionTime}{"\\n"}{end}' |
  while read n s c; do echo "$n $(( $(ts $c) - $(ts $s) ))"; done | sort -k2 -n > /var/tmp/.lab1431_2"""
b.nt('가장 오래 걸린 배치 Job 찾기',
     '보고서 배치 Job 네 개(`rep-daily`, `rep-weekly`, `rep-sales`, `rep-stock`)가 모두 끝났습니다. 요즘 배치가 느려졌다는 말이 나와서, **가장 오래 걸린 Job** 의 이름과 걸린 시간(초)을 기록해 두려고 합니다.\n\n'
     '`/tmp/slowest.txt` 에 `이름 초` 모양으로 한 줄을 저장하세요. 예: `rep-xxx 9` (초는 숫자만).\n\n'
     '걸린 시간은 Job 이 시작한 시각부터 끝난 시각까지입니다.',
     '`kubectl get jobs` 의 DURATION 열이 Job 마다 걸린 시간입니다. 정확한 시각을 보려면 `.status.startTime` 과 `.status.completionTime` 을 `-o jsonpath` 로 읽으세요. 이 터미널에서는 `date -u -D 형식 -d 시각 +%s` 처럼 `-D` 로 입력 시각의 모양(예: `%Y-%m-%dT%H:%M:%SZ`)을 알려 주면 `2026-01-01T09:00:00Z` 같은 글자를 초로 바꿔 줍니다.',
     "kubectl get jobs\n"
     "kubectl get jobs -o jsonpath='{range .items[*]}{.metadata.name} {.status.startTime} {.status.completionTime}{\"\\n\"}{end}' > /tmp/times.txt\n"
     "cat /tmp/times.txt\n"
     "while read n s c; do echo \"$n $(( $(date -u -D '%Y-%m-%dT%H:%M:%SZ' -d $c +%s) - $(date -u -D '%Y-%m-%dT%H:%M:%SZ' -d $s +%s) ))\"; done < /tmp/times.txt | sort -k2 -n | tail -1 > /tmp/slowest.txt\n"
     "cat /tmp/slowest.txt",
     SLOW,
     [chk('가장 오래 걸린 Job 의 이름이 맞다',
          'm=$(tail -1 /var/tmp/.lab1431_2 2>/dev/null | cut -d" " -f2); n=$(awk \'NF{print $1; exit}\' /tmp/slowest.txt 2>/dev/null); [ -n "$m" ] && [ -n "$n" ] && grep -qx "$n $m" /var/tmp/.lab1431_2'),
      chk('걸린 시간(초)이 맞다',
          'set -- $(tail -1 /var/tmp/.lab1431_2 2>/dev/null); [ -n "$2" ] || exit 1; '
          'v=$(awk \'NF{print $2; exit}\' /tmp/slowest.txt 2>/dev/null | tr -d "s"); case "$v" in ""|*[!0-9]*) exit 1;; esac; '
          'd=$((v - $2)); [ $d -ge -1 ] && [ $d -le 1 ]')])

# ---------- 3. CronJob 이미지 바꾸고 한 번 돌리기 ----------
CRON = CLEAN + """
cat <<EOF | kubectl create """ + N + """ -f - >/dev/null
apiVersion: batch/v1
kind: CronJob
metadata: {name: nightly}
spec:
  schedule: "30 3 * * *"
  jobTemplate:
    spec:
      backoffLimit: 0
      template:
        spec:
          restartPolicy: Never
          terminationGracePeriodSeconds: 1
          containers:
          - name: report
            image: nginx:1.26-alpine
            command: ["nginx", "-v"]
            resources: """ + RES + """
EOF"""
b.nt('CronJob 의 이미지를 바꾸고 다음 실행까지 기다리지 않고 돌려 보기',
     'CronJob `nightly` 는 매일 03:30(UTC, 스케줄 `30 3 * * *`)에 `nginx -v` 를 실행합니다(버전을 찍는 점검 작업이라고 생각하세요). 컨테이너 `report` 의 이미지를 `nginx:1.26-alpine` 에서 **`nginx:1.27-alpine` 으로** 바꾸세요.\n\n'
     '바꾼 뒤 다음 실행 시각까지 기다리지 말고, **이 CronJob 의 설정 그대로** Job 을 하나 만들어 지금 한 번 돌리세요. 그 실행이 끝나면 로그를 `/tmp/nightly.log` 에 저장합니다. 새 이미지로 돌았다면 로그에 `nginx/1.27` 이 보입니다.',
     '이미지는 `kubectl set image cronjob/이름 컨테이너=이미지` 로 바꿀 수 있습니다. CronJob 으로 Job 을 바로 만들 때는 `kubectl create job 새이름 --from=cronjob/이름` 을 씁니다. 끝날 때까지는 `kubectl wait --for=condition=complete job/새이름` 으로 기다리세요.',
     "kubectl set image cronjob/nightly report=nginx:1.27-alpine\n"
     "kubectl create job nightly-manual --from=cronjob/nightly\n"
     "kubectl wait --for=condition=complete job/nightly-manual --timeout=120s\n"
     "kubectl logs job/nightly-manual > /tmp/nightly.log\n"
     "cat /tmp/nightly.log",
     CRON,
     [chk('CronJob 의 이미지가 새 이미지로 바뀌었다',
          '[ "$(kubectl get cronjob nightly ' + N + ' -o jsonpath=\'{.spec.jobTemplate.spec.template.spec.containers[?(@.name=="report")].image}\' 2>/dev/null)" = nginx:1.27-alpine ]'),
      chk('이 CronJob 으로 만든 Job 이 새 이미지로 끝까지 돌았다',
          'kubectl get jobs ' + N + ' -o jsonpath=\'{range .items[?(@.metadata.ownerReferences[0].name=="nightly")]}{.metadata.ownerReferences[0].kind} {.spec.template.spec.containers[0].image} {.status.succeeded}{"\\n"}{end}\' 2>/dev/null | grep -qx "CronJob nginx:1.27-alpine 1"'),
      chk('/tmp/nightly.log 에 그 실행의 로그가 들어 있다',
          'grep -q "nginx/1\\.27\\." /tmp/nightly.log 2>/dev/null || exit 1; '
          'for j in $(kubectl get jobs ' + N + ' -o jsonpath=\'{range .items[?(@.metadata.ownerReferences[0].name=="nightly")]}{.metadata.name} {.spec.template.spec.containers[0].image}{"\\n"}{end}\' 2>/dev/null | awk \'$2=="nginx:1.27-alpine"{print $1}\'); do '
          '[ "$(kubectl logs job/$j ' + N + ' 2>/dev/null | tr -d "[:space:]")" = "$(tr -d "[:space:]" < /tmp/nightly.log)" ] && exit 0; done; exit 1')])

# ---------- 4. 혼자 다른 이미지로 도는 Pod ----------
DRIFT = CLEAN + """
cat <<EOF | kubectl create """ + N + """ -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: web}
spec:
  replicas: 3
  selector: {matchLabels: {app: web}}
  template:
    metadata: {labels: {app: web}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: web
        image: nginx:1.26-alpine
        resources: """ + RES + """
EOF
kubectl rollout status deploy/web """ + N + """ --timeout=120s >/dev/null 2>&1
p=$(kubectl get pods """ + N + """ -l app=web -o jsonpath='{range .items[*]}{.metadata.name}{"\\n"}{end}' | shuf | head -1)
echo "$p" > /var/tmp/.lab1431_4
kubectl set image pod/$p web=nginx:1.27-alpine """ + N + """ >/dev/null
for i in $(seq 1 90); do
  case "$(kubectl get pod $p """ + N + """ -o jsonpath='{.status.containerStatuses[0].image} {.status.containerStatuses[0].ready}' 2>/dev/null)" in *1.27-alpine\\ true) break;; esac
  sleep 1
done"""
b.nt('혼자 다른 이미지로 도는 Pod 찾아 바로잡기',
     'Deployment `web` 은 Pod 3개를 `nginx:1.26-alpine` 으로 띄웁니다. 그런데 누군가 시험해 본다며 **Pod 하나의 이미지만 직접 바꿔 놓아서**, 그 Pod 만 다른 버전으로 돌고 있습니다. Deployment 쪽 설정은 아무도 바꾸지 않았습니다.\n\n'
     '1. 그 Pod 의 이름을 `/tmp/drift.txt` 에 저장하세요.\n'
     '2. 세 Pod 가 모두 Deployment 에 적힌 이미지로 돌게 바로잡으세요. **Deployment 의 이미지는 바꾸지 않습니다.** (Pod 를 지우면 Deployment 가 설정대로 새 Pod 를 만들어 채웁니다.) Pod 3개가 모두 준비된 상태로 끝내세요.\n\n'
     '`kubectl get pods` 목록에는 이미지가 나오지 않으니 Pod 마다 이미지를 따로 꺼내 보세요.',
     '`kubectl get pods -l app=web -o custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[0].image` 처럼 열을 골라 보면 한눈에 비교됩니다. 바로잡은 뒤 `kubectl rollout status deploy/web` 으로 다시 3개가 준비됐는지 확인하세요.',
     "kubectl get pods -l app=web -o custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[0].image\n"
     "p=$(kubectl get pods -l app=web -o jsonpath='{range .items[*]}{.metadata.name} {.spec.containers[0].image}{\"\\n\"}{end}' | awk '$2!=\"nginx:1.26-alpine\"{print $1}')\n"
     "echo \"$p\" > /tmp/drift.txt\n"
     "kubectl delete pod \"$p\"\n"
     "kubectl rollout status deploy/web",
     DRIFT,
     [chk('/tmp/drift.txt 에 다른 이미지로 돌던 Pod 이름이 있다',
          'p=$(cat /var/tmp/.lab1431_4 2>/dev/null); [ -n "$p" ] && [ "$(tr -d "[:space:]" < /tmp/drift.txt 2>/dev/null | sed "s#^pods\\{0,1\\}/##")" = "$p" ]'),
      chk('Deployment 의 이미지는 원래대로다',
          '[ "$(kubectl get deploy web ' + N + ' -o jsonpath=\'{.spec.template.spec.containers[0].image}\' 2>/dev/null)" = nginx:1.26-alpine ]'),
      chk('Pod 3개가 모두 Deployment 의 이미지로 준비돼 있다',
          'for i in 1 2 3 4 5 6; do '
          'o=$(kubectl get pods ' + N + ' -l app=web -o jsonpath=\'{range .items[*]}{.metadata.name} {.spec.containers[0].image} {.status.containerStatuses[0].image} {.status.containerStatuses[0].ready} {.metadata.deletionTimestamp}{"\\n"}{end}\' 2>/dev/null); '
          '[ "$(echo "$o" | awk \'$2=="nginx:1.26-alpine" && $3 ~ /(^|\\/)nginx:1\\.26-alpine$/ && $4=="true" && NF==4\' | wc -l)" = 3 ] && [ "$(echo "$o" | grep -c .)" = 3 ] && exit 0; sleep 1; done; exit 1')])

# ---------- 5. 멈춰 있던 CronJob 의 빠진 날짜 메우기 ----------
BACKFILL = CLEAN + """
s=$(( $(od -An -N1 -tu1 /dev/urandom) % 20 + 3 ))
for k in 0 1 2; do printf '2026-11-%02d\\n' $((s + k)); done > /var/tmp/.lab1431_5
cat <<'EOF' | kubectl create """ + N + """ -f - >/dev/null
apiVersion: batch/v1
kind: CronJob
metadata: {name: daily-report}
spec:
  schedule: "0 2 * * *"
  suspend: true
  successfulJobsHistoryLimit: 10
  jobTemplate:
    spec:
      backoffLimit: 0
      template:
        spec:
          restartPolicy: Never
          terminationGracePeriodSeconds: 1
          containers:
          - name: report
            image: busybox:1.36
            command: ["sh", "-c", "d=${RUN_DATE:-$(date -u +%F)}; echo report for $d; sleep 1"]
            resources: """ + RES + """
EOF
kubectl get cronjob daily-report """ + N + """ -o jsonpath='{.metadata.uid}' > /var/tmp/.lab1431_5u
kubectl get cronjob daily-report """ + N + """ -o jsonpath='{.spec.jobTemplate.spec.template.spec.containers[0].command[2]}' > /var/tmp/.lab1431_5c
{ echo '[알림] daily-report 가 아래 날짜에 돌지 않았습니다(CronJob 이 멈춰 있었음).'; cat /var/tmp/.lab1431_5; } > /tmp/alert.txt"""
JOBROWS = ('kubectl get jobs ' + N + ' -o jsonpath=\'{range .items[*]}{.metadata.name}|{.spec.template.spec.containers[0].env[?(@.name=="RUN_DATE")].value}|'
           '{.spec.template.spec.containers[0].image}|{.status.succeeded}|{.spec.template.spec.containers[0].command[2]}{"\\n"}{end}\' 2>/dev/null')
b.nt('멈춰 있던 CronJob 의 빠진 날짜 메우기',
     '일일 보고서 CronJob `daily-report` 가 점검 때문에 멈춰(`suspend`) 있는 동안 며칠치 보고서가 만들어지지 않았습니다. 빠진 날짜는 `/tmp/alert.txt` 에 있습니다.\n\n'
     '이 보고서는 환경 변수 `RUN_DATE`(예: `2026-11-03`)가 있으면 그 날짜의 보고서를 만들고, 없으면 오늘 날짜로 만듭니다. **빠진 날짜마다 한 번씩**, CronJob 의 설정(이미지·명령) 그대로 Job 을 만들되 `RUN_DATE` 만 그 날짜로 넣어 돌리고, 모두 끝까지 돌게 하세요. 로그 첫 줄이 `report for 날짜` 로 나오면 그 날짜로 돈 것입니다.\n\n'
     '**CronJob 자체는 고치지 말고 멈춘 채로** 둡니다(다시 켜는 것은 내일 담당자가 합니다). 같은 날짜를 두 번 돌리면 보고서가 두 번 나가니 날짜마다 한 번만 돌립니다.',
     '`kubectl create job 이름 --from=cronjob/daily-report` 는 CronJob 의 설정으로 Job 을 만듭니다. 이미 만든 Job 의 Pod 템플릿은 바꿀 수 없으니, 만들기 **전에** 환경 변수를 넣어야 합니다. `--dry-run=client -o yaml` 로 Job 정의를 받은 뒤 `kubectl set env --local -f - 변수=값 -o yaml` 로 변수를 넣어 `kubectl apply -f -` 로 넘기면 파일 없이 이어집니다.',
     "cat /tmp/alert.txt\n"
     "for d in $(grep -E '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' /tmp/alert.txt); do\n"
     "  kubectl create job daily-report-$d --from=cronjob/daily-report --dry-run=client -o yaml |\n"
     "    kubectl set env --local -f - RUN_DATE=$d -o yaml | kubectl apply -f -\n"
     "done\n"
     "kubectl wait --for=condition=complete job --all --timeout=120s\n"
     "for j in $(kubectl get jobs -o name); do kubectl logs $j; done\n\n"
     "# Job 의 Pod 템플릿은 만든 뒤 바꿀 수 없어서(kubectl set env job/... 는 거부된다) 만들기 전에 넣는다.\n"
     "# CronJob 에 RUN_DATE 를 넣고 --from 으로 만들면 CronJob 설정이 바뀌어, 다시 켰을 때 매일 같은 날짜의 보고서가 나간다",
     BACKFILL,
     [chk('빠진 날짜마다 그 날짜로 보고서가 끝까지 돌았다',
          '[ -s /var/tmp/.lab1431_5 ] && [ -s /var/tmp/.lab1431_5c ] || exit 1; c=$(cat /var/tmp/.lab1431_5c); r=$(' + JOBROWS + '); '
          'for d in $(cat /var/tmp/.lab1431_5); do '
          'j=$(echo "$r" | awk -F"|" -v d="$d" -v c="$c" \'$2==d && $3=="busybox:1.36" && $4=="1" && $5==c {print $1; exit}\'); '
          '[ -n "$j" ] || exit 1; kubectl logs job/$j ' + N + ' 2>/dev/null | head -1 | grep -qx "report for $d" || exit 1; done; exit 0'),
      chk('같은 날짜를 두 번 돌리지 않았다',
          '[ -s /var/tmp/.lab1431_5 ] || exit 1; r=$(' + JOBROWS + '); '
          'for d in $(cat /var/tmp/.lab1431_5); do [ "$(echo "$r" | awk -F"|" -v d="$d" \'$2==d\' | wc -l)" = 1 ] || exit 1; done; exit 0'),
      chk('CronJob 은 멈춘 채 설정이 그대로다',
          '[ "$(kubectl get cronjob daily-report ' + N + ' -o jsonpath=\'{.metadata.uid}|{.spec.suspend}|{.spec.jobTemplate.spec.template.spec.containers[0].env}\' 2>/dev/null)" = "$(cat /var/tmp/.lab1431_5u 2>/dev/null)|true|" ] && '
          '[ "$(kubectl get cronjob daily-report ' + N + ' -o jsonpath=\'{.spec.jobTemplate.spec.template.spec.containers[0].command[2]}\' 2>/dev/null)" = "$(cat /var/tmp/.lab1431_5c 2>/dev/null)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# DURATION 이 가장 긴 Job 을 찾는다
kubectl get jobs

echo "rep-sales 20" > /tmp/slowest.txt

# 정확한 시각은 kubectl get job rep-sales -o yaml 의 status 에 startTime 과 completionTime 으로 있고, 그 차이가 DURATION 이다
# 1분을 넘기면 DURATION 이 2m5s 처럼 나온다. 초로 적으려면 125 로 바꿔야 한다''',
    4: EX + '''# Pod 마다 이미지를 꺼내 본다. 하나만 nginx:1.26-alpine 이 아니다
kubectl get pods -l app=web -o custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[0].image

echo web-7f9c6d5b4-m8r2t > /tmp/drift.txt
kubectl delete pod web-7f9c6d5b4-m8r2t
kubectl rollout status deploy/web

# 세 Pod 가 모두 같은 이미지인지 다시 본다
kubectl get pods -l app=web -o custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[0].image

# Deployment 는 Pod 의 개수를 맞출 뿐, 이미 떠 있는 Pod 의 이미지를 누가 바꿨는지는 살피지 않는다. 지우면 틀대로 새로 만든다''',
})

if __name__ == '__main__':
    preview(b)
