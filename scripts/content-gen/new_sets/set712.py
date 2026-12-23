import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 712: 워크로드와 설정 운영 손연습 6 (단원 7). 앞 손연습 세트: 487, 645, 666, 682, 694 (모두 다른 각도).
# 단원 7 퀴즈(132·134·136·145·147·289~293)의 ConfigMap·Secret·Deployment 주제를 "운영하다 막히는 지점"으로 해 보는 세트.
# 겹침 확인: category=k8s 의 terminal 퀘스트 제목 전체(세트 6~703)와 sibling 세트 파일(set641~set717)의 과제·퀴즈 제목을 대조했다. 병렬로 쓰이는 713(ConfigMap 스크립트 실행 권한·env 삭제)·714(서버 쪽 apply 충돌·managedFields)와
# 겹쳐서 내 초안의 "서버 쪽 apply 충돌"·"ConfigMap 스크립트 직접 실행"·SSA 순서 퀴즈는 뺐다. 남은 과제가 새로운 이유:
#   1 설정 해시 롤링: 236/645/703 은 rollout restart·kustomize 해시 이름, 647 은 kustomize 가 해시를 붙이는 까닭. 손으로 쓰는 "내용이 같으면 롤링하지 않고, 바뀌면 템플릿에 해시를 넣어 롤링하는" 배포 스크립트는 없음.
#   2 어노테이션이 너무 길어 거부: 653·666·671·702 는 last-applied 를 읽거나 prune 에 쓸 뿐, 큰 ConfigMap 의 262144 바이트 한도(Too long)는 없음(grep 0건). 714 의 SSA 는 소유권 충돌이라 다른 오류.
#   3 Secret 모든 키 풀기: 224 는 키 하나 풀기, 500 은 go-template 로 이름만, 289 는 base64 -d. 키 전체를 KEY=값으로 풀어 내는 base64decode 스크립트는 없음(grep base64decode 0건).
#   4 ConfigMap 을 쓰는 곳 찾기: 487 은 Pod 의 주인, 20/336 은 라벨 조회. 지우기 전에 envFrom·keyRef·volume·projected·initContainer 로 숨은 참조를 역추적하는 건 없음.
#   5 점검용 일괄 내리기·되돌리기: 345 는 조건부 scale 한 번, 23·290 은 개수 늘리기. 모든 Deployment 를 0 으로 내리고 원래 개수(0 이던 것 포함)로 복원하는 두 스크립트는 없음.
#   6 Secret 끝에 붙은 줄바꿈: 12·224·236·645 는 Secret 만들기·읽기. echo·--from-file 로 만든 값 끝의 \n 때문에 인증이 실패하는 함정을 찾아 고치는 건 없음(DB 검색 '줄바꿈' 0건).
#   7 diff 종료 코드 게이트: 342/647 은 diff 로 미리 보기, 713 은 diff 로 일치 확인만. 종료 코드 0/1/2(같음·다름·오류)를 구분해 CI 게이트 스크립트를 쓰는 건 없음.
# 퀴즈: 132/134/136/145/147/289~293 의 ConfigMap 퀴즈(키 이름·Secret 암호화 등)와 682(잠긴 Secret 교체)·703(PVC 보존 정책)과 다름 — 지운 ConfigMap 이 Running Pod·새 Pod 에 미치는 영향,
#   scale --all 한 줄, 점검 때문에 내렸다 올리는 순서.
# 사실 확인(k3s v1.35): apply 가 262144 바이트에서 거부, go-template base64decode, 지운 ConfigMap 의 환경 변수 참조는 Running Pod 유지·새 Pod CreateContainerConfigError,
#   kubectl diff 종료 코드 0·1·(오류)2. 학습자 edit 역할은 Deployment·ConfigMap·Secret·Pod 를 만들고 지울 수 있다.
# 쿼터(pods 12, limits.cpu 4)가 빠듯해 파드는 적게(busybox sleep), 채점용 Deployment 는 paused 로 만들어 Pod 를 만들지 않는다. 이미지 받기는 기다리지 않는다.

K = 'kubectl -n "$NS"'
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/.s712_*; "
         + K + " delete deployment --all --wait=false >/dev/null 2>&1; "
         + K + " delete cronjob nightly --ignore-not-found --wait=false >/dev/null 2>&1; "
         + K + " delete configmap app-conf big shared-cfg shared-cfg-v2 --ignore-not-found >/dev/null 2>&1; "
         + K + " delete secret app-cred shared-cfg billing-key db-cred --ignore-not-found >/dev/null 2>&1\n")

DOCS = [{"title": "ConfigMap", "url": "https://kubernetes.io/docs/concepts/configuration/configmap/"},
        {"title": "Secret", "url": "https://kubernetes.io/docs/concepts/configuration/secret/"},
        {"title": "kubectl scale", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_scale/"},
        {"title": "kubectl diff", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_diff/"},
        {"title": "Deployment", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"}]

b = SetBuilder(712, '설정 운영 손연습: 설정이 바뀔 때만 롤링, 큰 ConfigMap, Secret 전체 풀기, 쓰는 곳 찾기, 일괄 내렸다 올리기, Secret 끝의 줄바꿈, diff 종료 코드 게이트',
               '만들고 끝이 아닌 운영 장면을 해 봅니다. 설정 내용이 바뀔 때만 Pod 가 새로 뜨게 하는 스크립트, 어노테이션이 너무 길어 거부되는 큰 ConfigMap 올리기, Secret 의 모든 키를 한 번에 풀어 읽기, 지우기 전에 ConfigMap 을 쓰는 Deployment 를 숨은 참조까지 찾기, '
               '점검 때문에 모든 Deployment 를 내렸다가 원래 개수로 되돌리기, 끝에 줄바꿈이 붙어 인증이 실패하는 Secret 고치기, kubectl diff 의 종료 코드로 배포가 필요한지 판단하는 게이트 스크립트를 직접 해 봅니다.',
               'k8s', 'k8s', 7, 90, '🧰', DOCS, 712)

# ---------- 1. 설정이 바뀔 때만 롤링 ----------
S2 = CLEAN + r"""kubectl create configmap app-conf -n "$NS" --from-literal=app.conf=level=info >/dev/null
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: app
spec:
  replicas: 1
  strategy:
    type: Recreate
  selector:
    matchLabels:
      app: app
  template:
    metadata:
      labels:
        app: app
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox
        command: ["sleep", "3600"]
        volumeMounts:
        - name: conf
          mountPath: /etc/app
      volumes:
      - name: conf
        configMap:
          name: app-conf
EOF
kubectl rollout status deployment/app -n "$NS" --timeout=60s >/dev/null 2>&1
true"""
GEN = K + ' get deployment app -o jsonpath=\'{.metadata.generation}\''
CM = K + ' get configmap app-conf -o jsonpath=\'{.data.app\\.conf}\''
b.nt('설정이 바뀔 때만 Pod 가 새로 뜨게 하기',
     'Deployment `app` 은 ConfigMap `app-conf` 를 `/etc/app` 에 마운트해서 씁니다. ConfigMap 만 고치면 Pod 는 그대로라서, 설정을 바꿀 때마다 `rollout restart` 를 따로 해 왔는데 설정이 그대로여도 Pod 가 다시 뜨는 일이 잦습니다.\n\n'
     '`/tmp/sync.sh 설정파일` 을 만드세요. 설정 파일의 내용을 ConfigMap `app-conf` 의 키 `app.conf` 로 올리고, **내용이 바뀐 때만** Deployment `app` 의 Pod 템플릿이 바뀌어 새 Pod 가 뜨게 합니다. 같은 파일로 다시 실행하면 아무 것도 새로 뜨지 않아야 합니다.\n\n'
     '채점은 임시 설정 파일을 만들어 `sh /tmp/sync.sh 파일` 을 여러 번 실행하며 Deployment 의 변화를 봅니다.',
     'Pod 템플릿의 무엇이 바뀌면 새 Pod 가 뜨는지, 그리고 파일 내용에 따라 같아지거나 달라지는 값을 거기에 어떻게 실을지 생각해 보세요.',
     "cat > /tmp/sync.sh <<'EOF'\nh=$(sha256sum \"$1\" | cut -d' ' -f1)\nkubectl create configmap app-conf --from-file=app.conf=\"$1\" --dry-run=client -o yaml | kubectl apply -f - >/dev/null\n"
     "kubectl patch deployment app -p \"{\\\"spec\\\":{\\\"template\\\":{\\\"metadata\\\":{\\\"annotations\\\":{\\\"config-hash\\\":\\\"$h\\\"}}}}}\" >/dev/null\nEOF\n"
     "printf 'level=debug\\n' > /tmp/new.conf\nsh /tmp/sync.sh /tmp/new.conf; sh /tmp/sync.sh /tmp/new.conf\nkubectl rollout history deployment/app\n\n"
     "# 내용의 해시를 Pod 템플릿 어노테이션에 넣으면 내용이 바뀔 때만 템플릿이 바뀌어 롤링된다(Helm 의 checksum 어노테이션과 같은 방식). 같은 내용이면 patch 가 아무 것도 바꾸지 않는다",
     S2, [chk('스크립트가 있다', '[ -s /tmp/sync.sh ]'),
          chk('같은 내용으로 다시 실행하면 새 Pod 가 뜨지 않는다', 't=$(date +%s%N); printf "level=%s\\n" "$t" > /tmp/.s712_c; sh /tmp/sync.sh /tmp/.s712_c >/dev/null 2>&1; a=$(' + GEN + '); sleep 2; sh /tmp/sync.sh /tmp/.s712_c >/dev/null 2>&1; z=$(' + GEN + '); c=$(' + CM + '); rm -f /tmp/.s712_c; [ -n "$a" ] && [ "$a" = "$z" ] && [ "$c" = "level=$t" ]'),
          chk('내용이 바뀌면 Pod 템플릿이 바뀌고 ConfigMap 도 바뀐다', 't=$(date +%s%N); printf "level=a%s\\n" "$t" > /tmp/.s712_c; sh /tmp/sync.sh /tmp/.s712_c >/dev/null 2>&1; a=$(' + GEN + '); sleep 1; printf "level=b%s\\n" "$t" > /tmp/.s712_c; sh /tmp/sync.sh /tmp/.s712_c >/dev/null 2>&1; z=$(' + GEN + '); c=$(' + CM + '); rm -f /tmp/.s712_c; [ -n "$a" ] && [ -n "$z" ] && [ "$z" -gt "$a" ] && [ "$c" = "level=b$t" ]')])

# ---------- 2. 어노테이션이 너무 긴 ConfigMap ----------
S3 = CLEAN + r"""t=$(date +%s%N)
{ printf '%s' "$t"; head -c 300000 /dev/zero | tr '\0' 'x'; } > /tmp/.s712_blob
{ echo 'apiVersion: v1'; echo 'kind: ConfigMap'; echo 'metadata:'; echo '  name: big'; echo 'data:'; printf '  blob: "'; cat /tmp/.s712_blob; echo '"'; } > /tmp/big.yaml
cksum < /tmp/.s712_blob > /tmp/.s712_sum
rm -f /tmp/.s712_blob
true"""
b.nt('apply 가 어노테이션이 너무 길다며 거부할 때',
     '`/tmp/big.yaml` 은 큰 설정 값 하나를 담은 ConfigMap `big` 의 파일입니다(크기는 ConfigMap 한도 1MiB 안쪽입니다). 그런데 `kubectl apply -f /tmp/big.yaml` 은 거부됩니다. 오류 메시지를 읽어 보세요.\n\n'
     '**파일 내용을 줄이거나 나누지 말고**, 앞으로도 이 파일을 고쳐 `apply` 로 계속 반영할 수 있는 방식으로 ConfigMap `big` 을 올리세요.',
     'apply 는 일반적으로 마지막으로 적용한 내용 전체를 오브젝트 어노테이션에 복사해 둡니다. 그 기록 없이 적용하는 방식이 있습니다.',
     "kubectl apply -f /tmp/big.yaml          # Too long: may not be more than 262144 bytes\nkubectl apply --server-side -f /tmp/big.yaml\nkubectl get configmap big -o jsonpath='{.data.blob}' | wc -c\n\n"
     "# 클라이언트 쪽 apply 는 마지막으로 적용한 내용을 kubectl.kubernetes.io/last-applied-configuration 어노테이션에 통째로 넣는데, 어노테이션 전체 크기 한도가 256KiB(262144 바이트)다. 서버 쪽 apply 는 그 어노테이션을 쓰지 않고 managedFields 로 추적한다",
     S3, [chk('ConfigMap big 의 내용이 처음 파일 그대로다', '[ "$(' + K + ' get configmap big -o jsonpath=\'{.data.blob}\' | cksum)" = "$(cat /tmp/.s712_sum)" ]'),
          chk('이 파일로 계속 반영할 수 있게 올라갔다', K + ' get configmap big -o jsonpath=\'{.metadata.managedFields[*].operation}\' | grep -qw Apply')])

# ---------- 3. Secret 의 모든 키 풀기 ----------
S4 = CLEAN + r"""kubectl create secret generic app-cred -n "$NS" --from-literal=username=svc-app --from-literal=password='s3cr et=1' --from-literal=ca.crt=abc >/dev/null
true"""
MKSEC = lambda name, lits: K + ' create secret generic ' + name + ' ' + lits + ' >/dev/null'
b.nt('Secret 의 모든 키를 한 번에 풀어 읽기',
     '디버깅할 때마다 Secret 키를 하나씩 `base64 -d` 로 풀어 읽는 게 번거롭습니다. `/tmp/dump.sh 시크릿이름` 을 만드세요. 그 Secret 의 **모든 키**를 `키=값` 모양으로 한 줄에 하나씩 표준 출력에 내보냅니다. 값은 base64 를 푼 원래 글자이고, 줄 순서는 상관없습니다.\n\n'
     '시험용으로 Secret `app-cred` 가 있습니다. 키 이름에는 `ca.crt` 처럼 점이 들어갈 수 있고, 값에는 공백이나 `=` 가 들어갈 수 있으며 빈 값인 키도 있을 수 있습니다. 채점은 처음 보는 Secret 으로 실행해 봅니다.',
     '값이 base64 로 들어 있는 `.data` 는 키와 값의 목록입니다. kubectl 의 출력 템플릿에는 목록을 돌면서 값을 풀어 주는 기능이 있습니다.',
     "cat > /tmp/dump.sh <<'EOF'\nkubectl get secret \"$1\" -o go-template='{{range $k, $v := .data}}{{$k}}={{$v | base64decode}}{{\"\\n\"}}{{end}}'\nEOF\nsh /tmp/dump.sh app-cred\n\n"
     "# kubectl 의 go-template 은 range 로 .data(키→base64 값 맵)를 돌고, base64decode 함수로 값을 푼다. 점이 든 키(ca.crt)도, 빈 값도 그대로 나온다. jsonpath 로 .data.키 를 하나씩 쓰는 방식은 키 이름을 미리 알아야 한다",
     S4, [chk('스크립트가 있다', '[ -s /tmp/dump.sh ]'),
          chk('처음 보는 Secret 의 모든 키를 키=값으로 내보낸다', 't=$(date +%s%N); ' + MKSEC('s712-$t', "--from-literal=DB_PASS='p@ss w0rd=$1-'$t --from-literal=ca.crt=ca-$t --from-literal=API_TOKEN=tok-$t --from-literal=EMPTY=") + '; out=$(sh /tmp/dump.sh s712-$t 2>/dev/null | sort); ' + K + ' delete secret s712-$t --wait=false >/dev/null 2>&1; exp=$(printf \'API_TOKEN=tok-%s\\nDB_PASS=p@ss w0rd=$1-%s\\nEMPTY=\\nca.crt=ca-%s\\n\' $t $t $t | sort); [ "$out" = "$exp" ]'),
          chk('키가 하나뿐인 Secret 도 맞게 내보낸다', 't=$(date +%s%N); ' + MKSEC('s712b-$t', "--from-literal=only.key='a b=c d'$t") + '; out=$(sh /tmp/dump.sh s712b-$t 2>/dev/null); ' + K + ' delete secret s712b-$t --wait=false >/dev/null 2>&1; [ "$out" = "only.key=a b=c d$t" ]')])

# ---------- 4. ConfigMap 을 쓰는 곳 찾기 ----------
def dep(name, pod_extra, meta_extra='', spec_pre=''):
    return f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
{meta_extra}spec:
  replicas: 0
  selector:
    matchLabels:
      app: {name}
  template:
    metadata:
      labels:
        app: {name}
    spec:
{spec_pre}      containers:
      - name: app
        image: busybox
        command: ["sleep", "3600"]
{pod_extra}"""

CM_REF = lambda n: f"        env:\n        - name: MODE\n          valueFrom:\n            configMapKeyRef:\n              name: {n}\n              key: mode\n"
D5 = [
    dep('orders', CM_REF('shared-cfg')),
    dep('search', "        envFrom:\n        - configMapRef:\n            name: shared-cfg\n"),
    dep('mailer', "        volumeMounts:\n        - name: cfg\n          mountPath: /etc/cfg\n      volumes:\n      - name: cfg\n        configMap:\n          name: shared-cfg\n"),
    dep('billing', "        volumeMounts:\n        - name: all\n          mountPath: /etc/all\n      volumes:\n      - name: all\n        projected:\n          sources:\n          - secret:\n              name: billing-key\n          - configMap:\n              name: shared-cfg\n"),
    dep('gateway', "", spec_pre="      initContainers:\n      - name: warm\n        image: busybox\n        command: [\"true\"]\n        envFrom:\n        - configMapRef:\n            name: shared-cfg\n"),
    dep('cache', "        env:\n        - name: MODE\n          valueFrom:\n            secretKeyRef:\n              name: shared-cfg\n              key: mode\n"),
    dep('auth', "        volumeMounts:\n        - name: cfg\n          mountPath: /etc/cfg\n      volumes:\n      - name: cfg\n        configMap:\n          name: shared-cfg-v2\n"),
    dep('jobs', "        env:\n        - name: CONFIG_SOURCE\n          value: shared-cfg\n", meta_extra="  annotations:\n    docs/config: shared-cfg\n  labels:\n    cfg: shared-cfg\n"),
]
CRON5 = """apiVersion: batch/v1
kind: CronJob
metadata:
  name: nightly
spec:
  schedule: "0 3 * * *"
  suspend: true
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
          - name: job
            image: busybox
            command: ["true"]
            envFrom:
            - configMapRef:
                name: shared-cfg
"""
S5 = (CLEAN + "kubectl create configmap shared-cfg -n \"$NS\" --from-literal=mode=a >/dev/null\nkubectl create configmap shared-cfg-v2 -n \"$NS\" --from-literal=mode=b >/dev/null\n"
      "kubectl create secret generic shared-cfg -n \"$NS\" --from-literal=mode=s >/dev/null\nkubectl create secret generic billing-key -n \"$NS\" --from-literal=key=k >/dev/null\n"
      "kubectl apply -n \"$NS\" -f - >/dev/null <<'EOF'\n" + "---\n".join(D5 + [CRON5]) + "EOF\ntrue")
b.nt('ConfigMap 을 지우기 전에 쓰는 Deployment 찾기',
     'ConfigMap `shared-cfg` 를 정리하려고 합니다. 지우기 전에 이 ConfigMap 을 **참조하는 Deployment** 가 어느 것인지 모두 찾아 `/tmp/users.txt` 에 한 줄에 하나씩 이름만 적으세요. 순서는 상관없습니다.\n\n'
     '이 네임스페이스에는 Deployment 가 여럿 있고(복제본은 0 이라 Pod 는 없습니다), 이름이 비슷한 다른 ConfigMap 과 같은 이름의 Secret 도 있습니다. CronJob 처럼 Deployment 가 아닌 것은 적지 않습니다. 오브젝트는 건드리지 마세요.',
     '이름이 들어 있는 줄을 찾는 것만으로는 부족합니다. 그 줄이 ConfigMap 을 가리키는지, 어느 오브젝트의 어느 칸에 있는지를 보세요. 참조는 여러 자리에 숨어 있을 수 있습니다.',
     "kubectl get deployment -o yaml | grep -n 'shared-cfg'\n# 줄마다 앞뒤 문맥(configMapKeyRef / configMapRef / configMap: / secretKeyRef / 단순 문자열)과 어느 Deployment 인지 확인한다\nkubectl get deployment orders -o yaml | grep -B6 shared-cfg\nprintf 'billing\\ngateway\\nmailer\\norders\\nsearch\\n' > /tmp/users.txt\n\n"
     "# 참조 자리: env.valueFrom.configMapKeyRef(orders), envFrom.configMapRef(search), volumes.configMap(mailer), volumes.projected.sources.configMap(billing), initContainers 의 envFrom(gateway).\n"
     "# 아닌 것: Secret 이름이 같은 secretKeyRef(cache), 이름이 다른 shared-cfg-v2(auth), 글자만 같은 값·라벨·어노테이션(jobs), Deployment 가 아닌 CronJob(nightly)",
     S5, [chk('목록 파일이 있다', '[ -s /tmp/users.txt ]'),
          chk('ConfigMap 을 참조하는 Deployment 가 정확히 그 목록이다', 'got=$(sed "s#.*/##" /tmp/users.txt | tr -d " \\r" | sed "/^$/d" | sort -u | tr "\\n" " "); [ "$got" = "billing gateway mailer orders search " ]'),
          chk('Deployment 들은 그대로 있다', '[ $(' + K + ' get deployment -o name | wc -l) -eq 8 ] && ' + K + ' get configmap shared-cfg shared-cfg-v2 >/dev/null 2>&1')])

# ---------- 5. 점검용으로 모두 내렸다가 되돌리기 ----------
S6 = CLEAN + r"""for spec in web:2 api:1 worker:3 batch:0; do
  n=${spec%%:*}; r=${spec##*:}
  kubectl create deployment "$n" -n "$NS" --image=busybox --replicas="$r" -- sleep 3600 >/dev/null
done
true"""
# 채점용 Deployment 는 paused 로 만들어 Pod 를 만들지 않는다 (쿼터 보호). 개수는 실행 때마다 달라진다
DEPFN = lambda base: ("dep() { printf 'apiVersion: apps/v1\\nkind: Deployment\\nmetadata:\\n  name: %s\\nspec:\\n  paused: true\\n  replicas: %s\\n  selector:\\n    matchLabels:\\n      app: %s\\n  template:\\n    metadata:\\n      labels:\\n        app: %s\\n    spec:\\n      containers:\\n      - name: c\\n        image: busybox\\n---\\n' \"$1\" \"$2\" \"$1\" \"$1\"; }; "
         + K + ' delete deployment --all --wait=false >/dev/null 2>&1; sh /tmp/resume.sh >/dev/null 2>&1; t=$(date +%s%N); a=$((t%3+' + str(base) + ')); z=$((t/7%3+' + str(base - 1) + ')); '
         + '{ dep m1 $a; dep m2 0; dep m3 $z; } | ' + K + ' apply -f - >/dev/null; ')
RP = lambda n: K + ' get deployment ' + n + ' -o jsonpath=\'{.spec.replicas}\''
CLEANUP6 = '; sh /tmp/resume.sh >/dev/null 2>&1; ' + K + ' delete deployment --all --wait=false >/dev/null 2>&1'
b.nt('점검 때문에 모든 Deployment 를 내렸다가 원래대로',
     '점검 시간에는 이 네임스페이스의 **모든 Deployment 를 복제본 0 으로 내렸다가**, 끝나면 **각자 원래 개수로** 되돌려야 합니다. 두 스크립트를 만드세요.\n\n'
     '- `/tmp/pause.sh`: 지금 개수를 어딘가에 적어 두고 모두 0 으로 내린다.\n- `/tmp/resume.sh`: 적어 둔 개수로 되돌리고, 적어 둔 기록은 지운다.\n\n'
     '지금 있는 Deployment 이름만 쓰지 말고 몇 개가 있든 동작해야 합니다. 원래 0 이던 Deployment 는 되돌린 뒤에도 0 이어야 하고, 실수로 `pause.sh` 를 두 번 실행한 뒤 `resume.sh` 를 해도 처음 개수로 돌아와야 합니다. 시험용 Deployment 가 몇 개 있습니다. 되돌린 뒤 Pod 가 뜨기를 기다릴 필요는 없습니다(복제본 수만 맞으면 됩니다). 채점은 이 네임스페이스의 Deployment 를 모두 지우고 새로 만들어 실행합니다.',
     '개수는 조회 결과를 파일이나 어노테이션에 저장할 수 있습니다. 한 번 더 실행했을 때 이미 0 인 개수를 다시 저장하면 어떻게 되는지 생각해 보세요.',
     "cat > /tmp/pause.sh <<'EOF'\n[ -f /tmp/replicas.txt ] || kubectl get deployment -o jsonpath='{range .items[*]}{.metadata.name} {.spec.replicas}{\"\\n\"}{end}' > /tmp/replicas.txt\nkubectl scale deployment --all --replicas=0\nEOF\n"
     "cat > /tmp/resume.sh <<'EOF'\nwhile read n r; do kubectl scale deployment \"$n\" --replicas=\"$r\"; done < /tmp/replicas.txt\nrm -f /tmp/replicas.txt\nEOF\nsh /tmp/pause.sh; sh /tmp/pause.sh; kubectl get deployment\nsh /tmp/resume.sh; kubectl get deployment\n\n"
     "# 기록이 이미 있으면 다시 쓰지 않는다(둘째 pause 가 0 을 원래 값으로 저장하는 사고를 막는다). resume 은 기록을 지워 다음 점검이 새로 시작되게 한다. scale deployment --all 은 개수를 몰라도 한 번에 내린다",
     S6, [chk('스크립트가 둘 다 있다', '[ -s /tmp/pause.sh ] && [ -s /tmp/resume.sh ]'),
          chk('pause 하면 새로 만든 것까지 모든 Deployment 가 0 이 된다', '( ' + DEPFN(2) + 'sh /tmp/pause.sh >/dev/null 2>&1; n=$(' + K + ' get deployment -o name | wc -l); s=$(for d in m1 m2 m3; do ' + RP('$d') + '; done | tr -d "\\n")' + CLEANUP6 + '; [ "$n" -eq 3 ] && [ "$s" = 000 ] )'),
          chk('resume 하면 원래 개수로 돌아온다(0 이던 것은 0, pause 를 두 번 해도 같다)', '( ' + DEPFN(5) + 'sh /tmp/pause.sh >/dev/null 2>&1; sh /tmp/pause.sh >/dev/null 2>&1; sh /tmp/resume.sh >/dev/null 2>&1; s=$(for d in m1 m2 m3; do ' + RP('$d') + '; printf " "; done); ' + K + ' delete deployment --all --wait=false >/dev/null 2>&1; sh /tmp/resume.sh >/dev/null 2>&1; [ "$s" = "$a 0 $z " ] )')])

# ---------- 6. Secret 끝에 붙은 줄바꿈 ----------
S6B = CLEAN + r"""pw=SecretPw-$(date +%s%N)
echo "$pw" > /tmp/pw.txt
kubectl create secret generic db-cred -n "$NS" --from-literal=username=svc-batch --from-file=password=/tmp/pw.txt >/dev/null
true"""
b.nt('비밀번호가 맞는데 인증이 거부될 때',
     '배치 작업이 Secret `db-cred` 의 `password` 로 DB 에 로그인하는데 계속 인증이 거부됩니다. DB 는 비밀번호가 `/tmp/pw.txt` 에 적힌 글자와 **정확히 같아야** 받아 주고, 끝에 덧붙은 글자가 있어도 거부합니다.\n\n'
     'Secret 에 저장된 `password` 를 알아보고, **글자는 그대로** 두고 문제만 바로잡아 `db-cred` 를 고치세요. `username` 은 그대로 둡니다.',
     '저장된 값을 풀어서 눈으로 보기만 하면 놓치기 쉽습니다. 글자 수를 세거나 문자 하나하나를 보여 주는 도구로 끝을 살펴보세요. 값을 만든 방법도 단서입니다.',
     "kubectl get secret db-cred -o jsonpath='{.data.password}' | base64 -d | od -c | tail -3     # 끝에 \\n 이 붙어 있다\n"
     "tr -d '\\n' < /tmp/pw.txt > /tmp/pw1.txt\nkubectl create secret generic db-cred --from-literal=username=svc-batch --from-file=password=/tmp/pw1.txt --dry-run=client -o yaml | kubectl apply -f -\n"
     "kubectl get secret db-cred -o jsonpath='{.data.password}' | base64 -d | od -c | tail -3\n\n"
     "# 텍스트 파일은 보통 끝에 줄바꿈이 있고, --from-file 이나 echo 로 만든 값은 그것까지 그대로 Secret 에 들어간다. 그래서 눈으로는 같아 보여도 비교하면 달라진다. printf '%s' 나 echo -n, --from-literal 로 만들면 줄바꿈이 없다",
     S6B, [chk('저장된 password 가 파일의 비밀번호와 정확히 같다', '[ "$(' + K + ' get secret db-cred -o jsonpath=\'{.data.password}\' | base64 -d | cksum)" = "$(printf %s "$(cat /tmp/pw.txt)" | cksum)" ]'),
           chk('username 은 그대로다', '[ "$(' + K + ' get secret db-cred -o jsonpath=\'{.data.username}\' | base64 -d)" = svc-batch ]')])

# ---------- 7. kubectl diff 종료 코드 게이트 ----------
S7B = CLEAN + r"""cat > /tmp/shop.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
spec:
  paused: true
  replicas: 2
  selector:
    matchLabels:
      app: shop
  template:
    metadata:
      labels:
        app: shop
    spec:
      containers:
      - name: app
        image: busybox
        command: ["sleep", "3600"]
EOF
kubectl apply -n "$NS" -f /tmp/shop.yaml >/dev/null
true"""
GF = ("gf() { printf 'apiVersion: apps/v1\\nkind: Deployment\\nmetadata:\\n  name: %s\\nspec:\\n  paused: true\\n  replicas: %s\\n  selector:\\n    matchLabels:\\n      app: %s\\n  template:\\n    metadata:\\n      labels:\\n        app: %s\\n    spec:\\n      containers:\\n      - name: c\\n        image: busybox\\n' \"$1\" \"$2\" \"$1\" \"$1\"; }; "
      "t=$(date +%s%N); n=g$t; F=/tmp/.s712_g.yaml; gf $n 2 > $F; " + K + ' apply -f $F >/dev/null 2>&1; ')
GEND = '; ' + K + ' delete deployment $n --wait=false >/dev/null 2>&1; rm -f /tmp/.s712_g.yaml /tmp/.s712_h.yaml'
b.nt('배포할 변경이 있는지 알려 주는 게이트',
     'CI 에서 "배포할 변경이 있을 때만" 다음 단계로 넘어가려 합니다. `/tmp/gate.sh 파일` 을 만드세요. 매니페스트 파일을 클러스터와 **비교만** 하고(적용하면 안 됩니다) 결과를 한 단어로 출력하며, 같은 값으로 종료 코드도 냅니다.\n\n'
     '- 클러스터와 같다 → `SAME` 을 출력하고 종료 코드 0\n- 다르다(아직 없는 오브젝트라 새로 만들어질 때도 포함) → `CHANGED`, 종료 코드 1\n- 비교하지 못했다(파일이 틀렸거나 서버가 거부) → `ERROR`, 종료 코드 2\n\n'
     '시험용으로 Deployment `shop` 과 그 파일 `/tmp/shop.yaml` 이 있습니다(Pod 를 만들지 않도록 `paused: true`). 채점은 처음 보는 Deployment 파일로 세 경우를 모두 실행해 봅니다.',
     '`kubectl diff` 는 차이가 있는지를 종료 코드로 알립니다. 도움말 끝부분에서 코드마다의 뜻을 읽어 보고, "오류"와 "차이 있음"을 같은 것으로 취급하지 않도록 하세요.',
     "cat > /tmp/gate.sh <<'EOF'\nkubectl diff -f \"$1\" >/dev/null 2>&1\nrc=$?\ncase $rc in\n  0) echo SAME ;;\n  1) echo CHANGED; exit 1 ;;\n  *) echo ERROR; exit 2 ;;\nesac\nEOF\n"
     "sh /tmp/gate.sh /tmp/shop.yaml; echo rc=$?\nsed 's/replicas: 2/replicas: 3/' /tmp/shop.yaml > /tmp/v.yaml; sh /tmp/gate.sh /tmp/v.yaml; echo rc=$?\n\n"
     "# kubectl diff: 0 = 차이 없음, 1 = 차이 있음, 2 이상 = kubectl·diff 자체의 오류. 'if kubectl diff; then' 처럼 0 이냐 아니냐만 보면 오류도 '차이 있음'으로 오해한다. 출력(diff 본문)을 비어 있는지로 판단해도 오류(빈 출력)를 '같음'으로 잘못 읽는다",
     S7B, [chk('스크립트가 있다', '[ -s /tmp/gate.sh ]'),
           chk('클러스터와 같은 파일은 SAME 과 종료 코드 0', '( ' + GF + 'out=$(sh /tmp/gate.sh $F 2>/dev/null); rc=$?' + GEND + '; [ "$out" = SAME ] && [ "$rc" -eq 0 ] )'),
           chk('다른 파일(바뀐 값·새 오브젝트)은 CHANGED 와 종료 코드 1 이고 클러스터는 그대로다', '( ' + GF + 'gf $n 3 > $F; o1=$(sh /tmp/gate.sh $F 2>/dev/null); r1=$?; g1=$(' + K + ' get deployment $n -o jsonpath=\'{.metadata.generation}\'); gf new-$n 2 > /tmp/.s712_h.yaml; o2=$(sh /tmp/gate.sh /tmp/.s712_h.yaml 2>/dev/null); r2=$?; e=$(' + K + ' get deployment new-$n -o name 2>/dev/null)' + GEND + '; [ "$o1" = CHANGED ] && [ "$r1" -eq 1 ] && [ "$g1" = 1 ] && [ "$o2" = CHANGED ] && [ "$r2" -eq 1 ] && [ -z "$e" ] )'),
           chk('비교하지 못하면 ERROR 와 종료 코드 2', '( ' + GF + 'sed "s/kind: Deployment/kind: Foo/" $F > /tmp/.s712_h.yaml; o1=$(sh /tmp/gate.sh /tmp/.s712_h.yaml 2>/dev/null); r1=$?; printf "a: b: c:\\n  - [" > /tmp/.s712_h.yaml; o2=$(sh /tmp/gate.sh /tmp/.s712_h.yaml 2>/dev/null); r2=$?; sed "s/replicas: 2/replicas: many/" $F > /tmp/.s712_h.yaml; o3=$(sh /tmp/gate.sh /tmp/.s712_h.yaml 2>/dev/null); r3=$?' + GEND + '; [ "$o1" = ERROR ] && [ "$r1" -eq 2 ] && [ "$o2" = ERROR ] && [ "$r2" -eq 2 ] && [ "$o3" = ERROR ] && [ "$r3" -eq 2 ] )')])

# ---------- 퀴즈 ----------
b.choice('참조하는 ConfigMap 을 지우면', 'Deployment 의 Pod 가 환경 변수(`configMapKeyRef`)로 ConfigMap `app-cfg` 의 값을 받고 있습니다. 이 ConfigMap 을 지웠습니다(삭제는 거부되지 않았습니다). 이미 Running 인 Pod 와 이후에 새로 만들어지는 Pod 는 어떻게 될까요?',
         '환경 변수가 언제 채워지는지 생각해 보세요.',
         ['실행 중인 Pod 는 계속 돌지만 새로 뜨는 Pod 는 설정 오류로 멈춘다', '실행 중인 Pod 도 곧 종료되고 Deployment 가 새 Pod 를 만든다', '실행 중인 Pod 의 값은 비고 새로 뜨는 Pod 는 빈 값으로 잘 시작한다', '참조하는 Pod 가 있는 동안에는 ConfigMap 삭제가 거부된다'], 0,
         '환경 변수는 컨테이너가 **시작될 때** 한 번 채워지므로 이미 Running 인 컨테이너는 값을 그대로 갖고 계속 돕니다. 하지만 새로 만들어지는 Pod(스케일 아웃·롤아웃·재스케줄)와, 이미 있는 Pod 라도 컨테이너가 재시작되는 순간에는 참조를 풀지 못해 `CreateContainerConfigError` 로 멈춥니다. '
         '쿠버네티스는 ConfigMap 삭제를 참조 때문에 막지 않으므로, 지우기 전에 쓰는 곳을 찾아 두어야 합니다. `optional: true` 로 참조했다면 새 Pod 도 값 없이 시작합니다.')
b.fill('개수를 몰라도 한 번에 내리기', '네임스페이스의 모든 Deployment 를 개수 지정 없이 한 번에 복제본 0 으로 내리는 명령을 완성하세요.', '`scale` 은 대상 종류와 함께 모든 것을 고르는 옵션이 필요합니다.',
       'kubectl scale {0} --replicas=0', ['deployment --all', '--all', 'deployment -A', 'deployment -l', 'deployment/*'], [0],
       '`kubectl scale deployment --all --replicas=0` 은 현재 네임스페이스의 모든 Deployment 를 한 번에 내립니다. `--all` 앞에는 종류(deployment)가 필요하고, `-A` 는 scale 에 없는 옵션이며, `-l` 은 값(라벨 셀렉터)이 필요합니다. `deployment/*` 처럼 이름에 별표를 쓰는 방식도 지원하지 않습니다.')
b.order('점검 때문에 내렸다가 되돌리는 순서', 'Deployment 여러 개를 점검 때문에 잠시 내렸다가 원래대로 올립니다. 시작부터 끝까지 일어나야 하는 순서로 놓으세요. 개수는 내리기 전에 적어 두고, 올린 뒤에는 정말 준비됐는지까지 봅니다.', '무엇을 알아야 되돌릴 수 있고, 무엇이 끝나야 확인할 수 있는지 생각해 보세요.',
         ['kubectl get deployment 로 Pod 가 준비됐는지 확인한다', '각 Deployment 의 현재 복제본 수를 기록해 둔다', '점검 작업을 한다', '모든 Deployment 를 복제본 0 으로 내린다', '기록한 개수대로 복제본을 되돌린다'], [1, 3, 2, 4, 0],
         '내리기 전에 개수를 기록하지 않으면 원래 값을 알 수 없습니다(0 이던 Deployment 도 기록해야 합니다). 그다음 모두 0 으로 내리고 점검을 합니다. 끝나면 기록한 개수대로 되돌리고, 마지막으로 `READY` 열로 Pod 가 모두 준비됐는지 확인합니다. 확인은 되돌린 뒤에 합니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/tmp/pause.sh', runs=['sh /tmp/pause.sh', 'kubectl get deployment', 'sh /tmp/resume.sh'], also=[('/tmp/resume.sh', '\n#!/bin/sh\n# 기록을 한 줄씩 읽어 되돌린다. n 은 이름, r 은 원래 개수다\nwhile read n r; do\n  #[ kubectl scale 로 Deployment $n 의 복제본을 $r 로 되돌린다 (채우기 전에는 기록을 지우지 않게 exit 로 멈춘다)\n  #> 내릴 때와 같은 명령에 이름과 적어 둔 개수를 넣는다\n  #| exit 1\n  kubectl scale deployment "$n" --replicas="$r"\n  #]\ndone < /tmp/replicas.txt\nrm -f /tmp/replicas.txt    # 다음 점검이 새로 시작되게 기록을 지운다\n')], desc=[('두 스크립트를 만드세요.', '두 스크립트를 완성하세요.')], end='pause.sh 를 두 번 실행한 뒤 resume.sh 를 해도 처음 개수로 돌아오는지 직접 해 보면 첫 줄의 [ -f ... ] 가 왜 필요한지 보인다', code=r'''
#!/bin/sh
# 모든 Deployment 를 내리기 전에 지금 개수를 /tmp/replicas.txt 에 적어 둔다
#[ 기록 파일이 아직 없을 때만, Deployment 마다 "이름 복제본수" 를 한 줄씩 /tmp/replicas.txt 에 적는다 (kubectl get deployment --no-headers -o custom-columns=...)
#> 두 번째 실행에서는 이미 모두 0 이다. 그때 다시 적으면 원래 개수를 잃으므로, 파일이 있으면( [ -f 파일 ] ) 건너뛴다
[ -f /tmp/replicas.txt ] || kubectl get deployment --no-headers -o custom-columns=NAME:.metadata.name,N:.spec.replicas > /tmp/replicas.txt
#]
#[ kubectl scale deployment 로 모든 Deployment 의 복제본을 한 번에 0 으로 내린다 (이름 대신 --all 을 쓴다)
#> --all 은 이름을 몰라도 이 네임스페이스의 Deployment 를 모두 고른다
kubectl scale deployment --all --replicas=0
#]
'''),
})

if __name__ == '__main__':
    preview(b)
