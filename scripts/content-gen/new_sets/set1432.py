import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1432: k8s 단원 7(워크로드와 설정) 실습 전용 — ConfigMap·Secret 을 다루는 일상 작업 다섯 개. 퀴즈 없음.
# 뒤에 둘 세트: 132(네임스페이스, ConfigMap, Secret 한 줄씩 1/2, display_order 63).
# 비교한 세트: 단원 7 전체(12·22·487·645·666·682·694·712·735·791·819), 같은 도구를 쓰는 다른 단원
#   236·500·694:7(set env --from=configmap, --prefix, --keys), 714:4(평문 비밀 찾기만), 750:1(apply 어노테이션에 남은 평문), 818:5(로그에 찍히는 비밀번호),
#   712:3(Secret 전체 풀기, go-template)·712:6(Secret 끝의 줄바꿈), 499:3(--from-env-file), 487·682·645(patch cm·patch secret·stringData),
#   666:6(apply 로 env 지우기)·694(create 와 apply 로 ConfigMap 갱신), 792(리비전 사이의 차이), 211·310·725(replace·충돌).
# 겹치지 않게 고른 것:
#  1 Deployment 에 평문으로 적힌 비밀번호를 이미 있는 Secret 참조로 바꾸기(`set env --from=secret` 은 어느 세트에도 없다). 714:4 는 찾기만 한다.
#  2 셸이 바꿔 버리는 글자($·!·&)가 든 비밀번호로 Secret 만들기. 712:6 은 파일 끝 줄바꿈이고, 이 문제는 따옴표다.
#  3 DB 서버를 옮긴 뒤 여러 ConfigMap 의 값에 흩어진 옛 주소만 새 주소로 바꾸기(이름 안에 같은 글자가 든 다른 서버는 그대로).
#    값으로 ConfigMap 을 찾아 고치는 실습은 없다(712:4 는 ConfigMap 을 쓰는 Deployment 찾기, 1427·1436 은 Secret 을 기다리기·쓰는 Pod 찾기).
#    (2026-12-22 손질) 처음 3번은 '스테이징과 운영 ConfigMap 의 차이 찾기' 였으나 형제 세트 1434:1(dev·prod ConfigMap 키 맞추기)과 겹쳐 바꿨다.
#    겹침(받아들임): 5번의 키 하나 지우기는 1434:1 의 prod 에만 있는 키 지우기와 도구가 같다. 1432 는 단원 7 의 쉬운 한 키, 1434 는 목록 비교가 중심이다.
#  4 바꾸기 전에 ConfigMap 사본을 새 이름으로 만들고 원본 값 바꾸기(ConfigMap 복제는 없다).
#  5 ConfigMap 에서 안 쓰는 키 하나만 지우기, 지우고 다시 만들지 않고(키 지우기 실습은 없다. 666:6 은 Deployment 의 env).
# 값은 실행마다 무작위이고 기대값은 /var/tmp/.lab1432_* 에 남긴다. 채점은 학습자가 고칠 수 있는 ConfigMap 이 아니라 그 기대값과 비교한다.
# 측정(k3s v1.36.2, kubectl v1.36.2): set env --from=secret/이름 은 같은 이름의 평문 env 를 secretKeyRef 항목으로 바꾼다.
#   kubectl create -f 에 원본의 uid·resourceVersion 이 남아 있어도 이 버전에서는 만들어졌다(버전마다 다를 수 있어 문제 글은 지우라고 안내한다).
#   create 로 만든 ConfigMap 에 키를 뺀 매니페스트를 apply 하면 키가 남는다. JSON patch remove 로 키 하나가 지워진다.
#   학습자 이미지의 diff 는 busybox 라 기본 출력이 unified(-u) 모양이다.
# 이미지: busybox:1.36 (quest-images.txt). Pod 는 terminationGracePeriodSeconds 1, 작은 requests·limits.

DOCS = [{"title": "ConfigMap", "url": "https://kubernetes.io/docs/concepts/configuration/configmap/"},
        {"title": "Secret", "url": "https://kubernetes.io/docs/concepts/configuration/secret/"},
        {"title": "kubectl set env", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_set/kubectl_set_env/"}]

b = SetBuilder(1432, '설정 일상 손연습: 평문 비밀번호를 Secret 참조로, 특수 문자 든 비밀번호, DB 주소 옮긴 뒤 설정 고치기, 바꾸기 전 사본, 안 쓰는 키 하나 지우기',
               'ConfigMap 과 Secret 을 맡으면 자주 하게 되는 작은 일 다섯 가지를 직접 해 봅니다. Deployment 에 평문으로 적힌 비밀번호를 Secret 참조로 바꾸고, 셸이 바꿔 버리는 글자가 든 비밀번호를 그대로 담고, DB 서버를 옮긴 뒤 여러 설정에 흩어진 옛 주소를 고치고, 바꾸기 전에 사본을 떠 두고, 안 쓰는 키 하나만 지웁니다.',
               'k8s', 'k8s', 7, 63, '🗝️', DOCS, 1432)
b.use_case = '앱 설정과 비밀번호를 다룰 때 평문 노출을 Secret 참조로 바꾸고, 특수 문자 비밀번호를 정확히 담고, 서버 주소가 바뀌었을 때 설정을 빠짐없이 고치고, 백업을 떠 두고, 키 하나만 안전하게 지울 수 있어요.'

N = '-n "$NS"'
RES = '{requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 64Mi}}'
CLEAN = ("rm -f /tmp/*.txt /tmp/*.yaml /var/tmp/.lab1432_*; "
         "kubectl delete deploy,pod --all " + N + " --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; "
         "kubectl delete secret db-cred db-admin " + N + " --ignore-not-found >/dev/null 2>&1; "
         "kubectl delete cm orders-config billing-config report-config auth-config search-config app-config app-config-backup app-flags " + N + " --ignore-not-found >/dev/null 2>&1; true")


def DUMP(name):  # ConfigMap 의 data 를 키 이름순 '키=값' 줄로
    return "kubectl get cm " + name + " " + N + " -o go-template='{{range $k,$v := .data}}{{$k}}={{$v}}{{\"\\n\"}}{{end}}' 2>/dev/null"


def RAND(n):  # 영숫자 n 글자
    return "$(head -c 32 /dev/urandom | base64 | tr -dc 'a-z0-9' | cut -c1-" + str(n) + ")"


# ---------- 1. 평문 비밀번호를 Secret 참조로 ----------
API = CLEAN + """
pw=""" + RAND(12) + """
echo "$pw" > /var/tmp/.lab1432_1
kubectl create secret generic db-cred """ + N + """ --from-literal=DB_USER=app --from-literal=DB_PASSWORD="$pw" >/dev/null
cat <<EOF | kubectl create """ + N + """ -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: api}
spec:
  replicas: 1
  selector: {matchLabels: {app: api}}
  template:
    metadata: {labels: {app: api}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sleep", "7200"]
        env:
        - {name: APP_MODE, value: prod}
        - {name: DB_USER, value: app}
        - {name: DB_PASSWORD, value: "$pw"}
        resources: """ + RES + """
EOF
kubectl rollout status deploy/api """ + N + """ --timeout=120s >/dev/null 2>&1"""
b.nt('평문으로 적힌 비밀번호를 Secret 참조로 바꾸기',
     '보안 점검에서 Deployment `api` 가 걸렸습니다. 환경 변수 `DB_USER`, `DB_PASSWORD` 의 값이 Deployment 에 **평문으로** 적혀 있어서, `kubectl get deploy api -o yaml` 을 볼 수 있는 사람은 누구나 비밀번호를 읽을 수 있습니다.\n\n'
     '같은 값은 이미 Secret `db-cred` 에 키 `DB_USER`, `DB_PASSWORD` 로 들어 있습니다. 두 환경 변수가 **Secret `db-cred` 에서 값을 받도록** 바꾸세요. 앱이 받는 값은 지금과 같아야 하고, `APP_MODE` 는 그대로 둡니다. 바꾼 뒤 새 Pod 가 준비될 때까지 기다리세요.\n\n'
     '비밀번호를 ConfigMap 으로 옮기는 것은 답이 아닙니다(ConfigMap 도 평문입니다).',
     '`kubectl set env deployment/이름 --from=secret/시크릿이름` 은 Secret 의 키마다 Secret 을 가리키는 환경 변수를 만듭니다. 같은 이름의 평문 변수가 있으면 어떻게 바뀌는지 `-o yaml` 로 확인해 보세요.',
     "kubectl get deploy api -o jsonpath='{.spec.template.spec.containers[0].env}'; echo\n"
     "kubectl set env deployment/api --from=secret/db-cred\n"
     "kubectl rollout status deployment/api\n"
     "kubectl get deploy api -o jsonpath='{.spec.template.spec.containers[0].env}'; echo\n\n"
     "# 옛 ReplicaSet 의 Pod 템플릿(롤아웃 이력)에는 평문 비밀번호가 그대로 남아 있으니, 실제로는 비밀번호를 교체해야 한다",
     API,
     [chk('Deployment 와 ConfigMap 어디에도 비밀번호가 평문으로 없다',
          'pw=$(cat /var/tmp/.lab1432_1 2>/dev/null); [ -n "$pw" ] || exit 1; kubectl get deploy api ' + N + ' -o yaml >/tmp/.s1432 2>/dev/null || exit 1; '
          'kubectl get cm ' + N + ' -o yaml >>/tmp/.s1432 2>/dev/null; r=0; grep -qF "$pw" /tmp/.s1432 && r=1; rm -f /tmp/.s1432; exit $r'),
      chk('두 환경 변수가 Secret db-cred 에서 값을 받는다',
          'kubectl get deploy api ' + N + ' -o jsonpath=\'{.spec.template.spec.containers[0].env[*].valueFrom.secretKeyRef.name} {.spec.template.spec.containers[0].envFrom[*].secretRef.name}\' 2>/dev/null | grep -qw db-cred || exit 1; '
          '! kubectl get deploy api ' + N + ' -o jsonpath=\'{range .spec.template.spec.containers[0].env[*]}{.name}={.value}{"\\n"}{end}\' 2>/dev/null | grep -Eq "^DB_(USER|PASSWORD)=."'),
      chk('새 Pod 가 준비됐고 앱이 받는 값이 그대로다',
          'pw=$(cat /var/tmp/.lab1432_1 2>/dev/null); [ -n "$pw" ] || exit 1; kubectl rollout status deploy/api ' + N + ' --timeout=10s >/dev/null 2>&1 || exit 1; '
          'kubectl exec deploy/api ' + N + ' -- printenv >/tmp/.s1432e 2>/dev/null; r=1; '
          'grep -qx "DB_PASSWORD=$pw" /tmp/.s1432e && grep -qx "DB_USER=app" /tmp/.s1432e && grep -qx "APP_MODE=prod" /tmp/.s1432e && r=0; rm -f /tmp/.s1432e; exit $r')])

# ---------- 2. 특수 문자가 든 비밀번호 ----------
ADMIN = CLEAN + """
r=""" + RAND(4) + """
pw='Zq7$HOME!x&'"$r"
printf '%s' "$pw" > /var/tmp/.lab1432_2
printf '[DBA] db-admin 계정 새 비밀번호입니다. 아래 줄 그대로, 앞뒤 공백 없이 쓰세요.\\n%s\\n' "$pw" > /tmp/dba-message.txt"""
b.nt('셸이 바꿔 버리는 글자가 든 비밀번호로 Secret 만들기',
     'DBA 가 새 관리자 비밀번호를 보내왔습니다. `/tmp/dba-message.txt` 의 둘째 줄이 비밀번호입니다. Secret **`db-admin`** 을 만들어 키 `username` 에는 `admin`, 키 `password` 에는 **그 비밀번호를 한 글자도 다르지 않게** 넣으세요.\n\n'
     '비밀번호에는 `$`, `!`, `&` 처럼 셸이 특별하게 다루는 글자가 들어 있습니다. 명령에 그냥 적거나 큰따옴표로 감싸면 셸이 일부를 다른 글자로 바꾸거나 명령을 끊어 버릴 수 있습니다. 끝에 줄바꿈이 붙어도 다른 비밀번호가 됩니다.\n\n'
     '만든 뒤에는 Secret 에서 값을 꺼내 풀어 보고 메시지와 같은지 꼭 확인하세요.',
     '셸이 아무것도 바꾸지 않게 하려면 값을 **작은따옴표**로 감쌉니다: `kubectl create secret generic 이름 --from-literal=키=\'값\'`. 확인은 `kubectl get secret 이름 -o jsonpath=\'{.data.password}\' | base64 -d` 로 합니다.',
     "cat /tmp/dba-message.txt\n"
     "kubectl create secret generic db-admin --from-literal=username=admin --from-literal=password=\"$(sed -n 2p /tmp/dba-message.txt)\"\n"
     "kubectl get secret db-admin -o jsonpath='{.data.password}' | base64 -d; echo",
     ADMIN,
     [chk('Secret db-admin 의 username 이 맞다',
          '[ "$(kubectl get secret db-admin ' + N + ' -o jsonpath=\'{.data.username}\' 2>/dev/null | base64 -d 2>/dev/null)" = admin ]'),
      chk('Secret db-admin 의 password 가 메시지의 비밀번호와 한 글자도 다르지 않다',
          '[ -s /var/tmp/.lab1432_2 ] || exit 1; kubectl get secret db-admin ' + N + ' -o jsonpath=\'{.data.password}\' 2>/dev/null | base64 -d > /tmp/.s1432p 2>/dev/null; '
          'r=1; cmp -s /tmp/.s1432p /var/tmp/.lab1432_2 && r=0; rm -f /tmp/.s1432p; exit $r')])

# ---------- 3. DB 주소를 옮긴 뒤 옛 주소를 쓰는 ConfigMap 모두 고치기 ----------
HOSTRE = '(^|[^a-z0-9.-])db-old[.]internal($|[^a-z0-9.-])'
CMS = 'auth-config billing-config orders-config report-config search-config'
MOVE = CLEAN + r"""
D=/var/tmp/.lab1432_3d; mkdir -p $D
r() { echo $(( $(od -An -N1 -tu1 /dev/urandom) % $1 )); }
p=$(( 3300 + $(r 9) ))
set -- $(printf 'orders\nbilling\nreport\nauth\nsearch\n' | shuf)
printf 'DB_URL=jdbc:mysql://db-old.internal:%s/%s\nLOG_LEVEL=info\nPOOL_SIZE=%s\n' $p $1 $(( 5 + $(r 10) )) > $D/$1
printf 'DB_HOST=db-old.internal\nDB_NAME=%s\nDB_PORT=%s\n' $2 $p > $D/$2
printf 'ARCHIVE_URL=jdbc:mysql://archive-db-old.internal:%s/archive\nDB_URL=jdbc:mysql://db-old.internal:%s/%s?useSSL=true\n' $p $p $3 > $D/$3
printf 'CACHE_HOST=cache.internal\nTIMEOUT_SEC=%s\n' $(( 10 + $(r 20) )) > $D/$4
printf 'ARCHIVE_HOST=archive-db-old.internal\nARCHIVE_PORT=%s\n' $p > $D/$5
for c in $1 $2 $3 $4 $5; do kubectl create cm $c-config NSARG --from-env-file=$D/$c >/dev/null; done
for c in $(printf '%s\n' $1 $2 $3 $4 $5 | sort); do sed -E 's/HOSTRE/\1db-new.internal\2/g' $D/$c | sort | sed "s/^/$c-config:/"; done > /var/tmp/.lab1432_3
rm -rf $D""".replace('NSARG', N).replace('HOSTRE', HOSTRE)
ALLCM = 'for c in ' + CMS + '; do ' + DUMP('$c') + ' | sed "s/^/$c:/"; done'
b.nt('DB 주소를 옮긴 뒤 옛 주소를 쓰는 설정 모두 고치기',
     'DB 서버를 `db-old.internal` 에서 **`db-new.internal`** 로 옮겼습니다. 이 네임스페이스에는 앱마다 ConfigMap(`...-config`)이 있는데, 어느 앱이 어느 키에 DB 주소를 적었는지는 앱마다 다릅니다.\n\n'
     'ConfigMap 의 값 중 **`db-old.internal` 을 가리키는 곳을 모두 찾아 `db-new.internal` 로** 바꾸세요.\n\n'
     '- 주소의 나머지(포트, DB 이름, `?` 뒤 옵션)와 다른 키는 그대로 둡니다.\n'
     '- 아카이브 서버 **`archive-db-old.internal`** 은 옮기지 않았습니다. 이름 안에 같은 글자가 들어 있지만 다른 서버이니 그대로 둡니다.',
     '먼저 `kubectl get configmap -o yaml | grep -n db-old` 로 어디에 쓰였는지 찾으세요. 키 하나의 값은 `kubectl patch configmap 이름 --type merge -p \'{"data":{"키":"새 값"}}\'` 로 바꿀 수 있습니다. `sed` 로 한꺼번에 바꾼다면 아카이브 서버 이름까지 바뀌지 않는지 꼭 확인하세요.',
     "kubectl get configmap -o yaml | grep -n db-old\n"
     "for cm in $(kubectl get configmap -o name); do\n"
     "  kubectl get $cm -o go-template='{{range $k,$v := .data}}{{$k}}={{$v}}{{\"\\n\"}}{{end}}' |\n"
     "    grep -E '" + HOSTRE + "' | while IFS='=' read -r k v; do\n"
     "      nv=$(echo \"$v\" | sed -E 's/" + HOSTRE + "/\\1db-new.internal\\2/g')\n"
     "      kubectl patch $cm --type merge -p \"{\\\"data\\\":{\\\"$k\\\":\\\"$nv\\\"}}\"\n"
     "    done\n"
     "done\n"
     "kubectl get configmap -o yaml | grep -n db-\n\n"
     "# 앞뒤 글자를 확인하지 않고 db-old.internal 을 바꾸면 archive-db-old.internal 도 archive-db-new.internal 로 바뀌어 없는 서버를 가리킨다",
     MOVE,
     [chk('옛 DB 주소를 가리키는 값이 남아 있지 않다',
          'o=$(' + ALLCM + '); [ "$(echo "$o" | grep -c .)" -ge 9 ] && ! echo "$o" | grep -Eq "' + HOSTRE + '"'),
      chk('바꿀 곳만 새 주소로 바뀌고 나머지는 그대로다',
          '[ -s /var/tmp/.lab1432_3 ] && [ "$(' + ALLCM + ')" = "$(cat /var/tmp/.lab1432_3)" ]')])

# ---------- 4. 바꾸기 전에 사본 만들기 ----------
CONF = CLEAN + """
r=""" + RAND(5) + """
kubectl create cm app-config """ + N + """ --from-literal=api_url=https://api-$r.example.com --from-literal=cache_ttl=$(( $(od -An -N1 -tu1 /dev/urandom) + 30 )) \\
  --from-literal=db_host=db-$r.internal --from-literal=log_level=info --from-literal=pool_size=$(( $(od -An -N1 -tu1 /dev/urandom) % 20 + 5 )) >/dev/null
""" + DUMP('app-config') + """ > /var/tmp/.lab1432_4
kubectl get cm app-config """ + N + """ -o jsonpath='{.metadata.uid}' > /var/tmp/.lab1432_4u"""
b.nt('설정을 바꾸기 전에 사본 떠 두기',
     'ConfigMap `app-config` 의 `log_level` 을 `info` 에서 `debug` 로 바꾸려고 합니다. ConfigMap 에는 되돌리기 이력이 없으니, **바꾸기 전에** 지금 내용을 그대로 담은 사본 ConfigMap **`app-config-backup`** 을 만들어 두세요. 그다음 원본 `app-config` 의 `log_level` 만 `debug` 로 바꿉니다.\n\n'
     '- 사본에는 바꾸기 **전** 값이 모든 키에 그대로 들어 있어야 합니다.\n'
     '- 원본은 지우고 다시 만들지 말고, `log_level` 말고 다른 키는 건드리지 않습니다.',
     '`kubectl get configmap app-config -o yaml > 파일` 로 받은 뒤, `metadata` 의 `name` 을 새 이름으로 바꾸고 원본을 가리키는 `uid`·`resourceVersion`·`creationTimestamp` 줄은 지운 다음 `kubectl create -f 파일` 하세요. 값 하나만 바꿀 때는 `kubectl patch configmap 이름 -p \'{"data":{"키":"값"}}\'` 를 씁니다.',
     "kubectl get configmap app-config -o yaml > /tmp/backup.yaml\n"
     "sed -i -e 's/^  name: app-config$/  name: app-config-backup/' -e '/^  uid:/d' -e '/^  resourceVersion:/d' -e '/^  creationTimestamp:/d' /tmp/backup.yaml\n"
     "kubectl create -f /tmp/backup.yaml\n"
     "kubectl patch configmap app-config -p '{\"data\":{\"log_level\":\"debug\"}}'\n"
     "kubectl get configmap app-config app-config-backup -o yaml",
     CONF,
     [chk('사본에 바꾸기 전 내용이 그대로 들어 있다',
          '[ -s /var/tmp/.lab1432_4 ] && [ "$(' + DUMP('app-config-backup') + ')" = "$(cat /var/tmp/.lab1432_4)" ]'),
      chk('원본은 log_level 만 바뀌었다',
          '[ -s /var/tmp/.lab1432_4 ] && [ "$(' + DUMP('app-config') + ')" = "$(sed "s/^log_level=info$/log_level=debug/" /var/tmp/.lab1432_4)" ]'),
      chk('원본을 지우고 다시 만들지 않았다',
          '[ -s /var/tmp/.lab1432_4u ] && [ "$(kubectl get cm app-config ' + N + ' -o jsonpath=\'{.metadata.uid}\' 2>/dev/null)" = "$(cat /var/tmp/.lab1432_4u)" ]')])

# ---------- 5. 안 쓰는 키 하나 지우기 ----------
FLAGS = CLEAN + """
r=""" + RAND(6) + """
dm=$(printf 'on\\noff\\n' | shuf | head -1)
kubectl create cm app-flags """ + N + """ --from-literal=beta_search=$r --from-literal=dark_mode=$dm --from-literal=legacy_banner="spring-sale-$r" \\
  --from-literal=max_items=$(( $(od -An -N1 -tu1 /dev/urandom) + 10 )) --from-literal=new_checkout=on >/dev/null
""" + DUMP('app-flags') + """ | grep -v '^legacy_banner=' > /var/tmp/.lab1432_5
kubectl get cm app-flags """ + N + """ -o jsonpath='{.metadata.uid}' > /var/tmp/.lab1432_5u"""
b.nt('ConfigMap 에서 안 쓰는 키 하나만 지우기',
     '지난 행사 배너 기능을 걷어냈습니다. ConfigMap `app-flags` 에서 더는 쓰지 않는 키 **`legacy_banner` 만** 지우세요.\n\n'
     '- 다른 키와 값은 그대로 둡니다.\n'
     '- 이 ConfigMap 은 여러 앱이 같이 쓰고 있어서 **지우고 다시 만들면 안 됩니다**(잠깐이라도 없으면 그 사이 뜨는 Pod 가 시작하지 못할 수 있습니다). 있는 오브젝트에서 키만 빼세요.',
     '`kubectl patch configmap 이름 --type=json -p \'[{"op":"remove","path":"/data/키이름"}]\'` 는 키 하나를 지웁니다. `kubectl edit configmap 이름` 으로 그 줄을 지워도 됩니다. 키를 뺀 YAML 을 `apply` 하는 방법은 키가 남을 수 있으니 결과를 꼭 확인하세요.',
     "kubectl get configmap app-flags -o yaml\n"
     "kubectl patch configmap app-flags --type=json -p '[{\"op\":\"remove\",\"path\":\"/data/legacy_banner\"}]'\n"
     "kubectl get configmap app-flags -o yaml",
     FLAGS,
     [chk('legacy_banner 키가 없어졌다',
          'kubectl get cm app-flags ' + N + ' >/dev/null 2>&1 && ! ' + DUMP('app-flags') + ' | grep -q "^legacy_banner="'),
      chk('나머지 키와 값은 그대로다',
          '[ -s /var/tmp/.lab1432_5 ] && [ "$(' + DUMP('app-flags') + ' | grep -v "^legacy_banner=")" = "$(cat /var/tmp/.lab1432_5)" ]'),
      chk('ConfigMap 을 지우고 다시 만들지 않았다',
          '[ -s /var/tmp/.lab1432_5u ] && [ "$(kubectl get cm app-flags ' + N + ' -o jsonpath=\'{.metadata.uid}\' 2>/dev/null)" = "$(cat /var/tmp/.lab1432_5u)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''# 옛 주소가 쓰인 줄과, 그 줄이 어느 ConfigMap 의 것인지(그 아래 name:) 본다
kubectl get configmap -o yaml | grep -E 'db-old|^    name:'

# 찾은 ConfigMap 을 하나씩 연다. vi 가 열리면 db-old.internal 을 db-new.internal 로 고치고 :wq 로 저장한다
# archive-db-old.internal 은 다른 서버이니 건드리지 않는다
kubectl edit configmap orders-config
kubectl edit configmap billing-config
kubectl edit configmap report-config

# archive-db-old 만 남았으면 끝이다
kubectl get configmap -o yaml | grep -n db-

# 한꺼번에 바꾸면 archive-db-old.internal 도 archive-db-new.internal 로 바뀌어 없는 서버를 가리킨다''',
})

if __name__ == '__main__':
    preview(b)
