import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 764: k8s 인그레스 HTTPS·스토리지·서비스 연결 손연습 — TLS Secret 만들어 붙이기, 인증서가 안 붙는 Ingress 고치기, 컨트롤러가 무시하는 Ingress(클래스·호스트 오타),
# ReadWriteOncePod 볼륨에 묶여 멈춘 배포, 한 PVC 를 Pod 마다 자기 폴더로 나눠 쓰기, 데이터가 든 PVC 를 이름 오타 때문에 못 붙인 Pod, 루프백에만 떠 있는 앱.
# 겹침 점검(DB 의 k8s 터미널·선택형·채우기·순서 제목 전체 + 형제 파일 set641~set760 의 과제·퀴즈 제목, 단원 8 세트 13·25·37·80·108·122·348·422·489·512 와 630·682·714·629·499·645·496·494·740 은 본문까지 읽음):
#  - 25:6·489:1·630:2·630:3 은 Ingress 규칙(호스트·경로·pathType·백엔드 포트)만 만들거나 API 객체로 채점했다. TLS(spec.tls·secretName·`create secret tls`)·ingressClassName 은 DB 어디에도 없다(grep 0건).
#    → 1·2·3 은 컨트롤러(k3s 기본 traefik)가 실제로 내주는 인증서와 응답으로 채점한다. 로컬 k3d 에서 확인한 사실(운영도 같은 k3d/k3s):
#      Ingress 는 traefik 이 처리해 ADDRESS 가 채워지고, 노드 80·443 으로 Host 헤더/SNI 를 보내면 응답한다. 없는 클래스(nginx)를 적으면 ADDRESS 가 비고 404.
#      Secret 이 없거나(이름 오타) 키 이름이 tls.crt/tls.key 가 아니거나 다른 네임스페이스에 있으면 인증서 주체가 `TRAEFIK DEFAULT CERT` 로 나온다.
#      tls.hosts 를 틀리게 적어도 traefik 은 인증서의 SAN 으로 고르므로 구분되지 않는다 → 그 오타는 채점·설명에 쓰지 않았다.
#    traefik 은 호스트가 겹치면 네임스페이스끼리 섞이므로 호스트에 $NS 를 넣고, 인증서는 setup 이 helm template 의 genSelfSignedCert 로 호스트마다 새로 만들어 /tmp/certs 에 둔다(학습자 이미지에는 openssl 이 없다. 와일드카드 한 장을 쓰면 다른 학습자가 올린 같은 인증서가 traefik 저장소에 섞여 "기본 인증서" 증상이 사라진다).
#  - 13·512·714·682: PVC 만들기·마운트·Pending(WaitForFirstConsumer)·접근 모드 RWX 거절·쿼터·StatefulSet 복원. ReadWriteOncePod 는 DB·형제 파일 어디에도 없다(grep 0건).
#    629:order(Multi-Attach 로그 읽기)·496(Recreate 전략 바꾸기)·683(Recreate 의 틀린 이미지)과 달리 4 는 "RWOP 볼륨 때문에 롤링 업데이트가 멈추는" 실제 클러스터 상황을 고치고 데이터가 남는지 본다.
#  - 494:7(ConfigMap 의 subPath 로 파일 하나)·157/208/309 선택형(subPath 함정): subPathExpr(환경 변수로 Pod 마다 다른 하위 폴더)는 없다(grep 0건).
#  - 512 의 PVC 이름 문제는 Bound/Pending 이유 읽기, 23 은 이미지·ConfigMap·Secret 이름 오타. 없는 claimName 때문에 Pending 인 Pod 와 "이미 데이터가 든 PVC 를 새로 만들어 버리면 데이터를 잃는다"는 없다.
#  - 23:2·227·499·645: Service 의 셀렉터·targetPort 번호·이름 있는 포트 만들기. 엔드포인트도 정상인데 앱이 127.0.0.1 에만 듣고 있어 거절되는 경우는 없다(grep 127.0.0.1 0건).
# 새 각도:
#  1 인증서·키 파일로 TLS Secret 을 만들고 Ingress 에 붙인다 → 실제로 그 인증서(CN=shop-$NS.example.com)가 나가는지, 백엔드 응답이 오는지로 채점
#  2 Ingress 는 있는데 기본 인증서가 나간다: 이름이 다른 Secret(shop-cert)·generic 으로 만들어 키 이름이 틀린 Secret 두 겹을 풀어야 한다
#  3 Ingress 가 만들어졌는데 404: ADDRESS 가 빈 것(클래스)과 호스트 철자 두 겹을 고친다. 옆에 정상인 Ingress 가 있어 CLASS·ADDRESS 열을 견줄 수 있다
#  4 ReadWriteOncePod PVC 를 쓰는 Deployment 의 이미지를 올렸더니 새 Pod 가 Pending: 롤링 업데이트가 옛 Pod 의 볼륨을 못 놓아 멈춘다. 전략을 고쳐 끝내되 PVC·데이터는 그대로
#  5 한 PVC 를 Pod 둘이 같은 파일에 섞어 쓴다 → subPathExpr 로 Pod 이름 폴더로 나눈다
#  6 이미 데이터가 든 PVC(notes-data)가 있는데 Deployment 가 notes-pvc 를 가리켜 Pending: 새 PVC 를 만들면 데이터가 비어 보인다 → 기존 PVC 에 붙인다
#  7 엔드포인트는 있는데 거절(Connection refused): 앱이 127.0.0.1 에서만 듣는다 → 바인딩 주소를 고친다
# 샌드박스 한계: 학습자(edit 역할)는 IngressClass(클러스터 범위)를 읽을 수 없고 Endpoints·EndpointSlice 를 만들 수 없어(셀렉터 없는 Service 손연습은 못 한다) 쓰지 않았다.
#   PodSecurity baseline·쿼터(pods 12, pvc 4 …)·LimitRange etude-limits 안에서 busybox:1.36·1.37 만 쓴다(httpd 가 있어 nginx 가 필요 없다). 모든 Pod 는 terminationGracePeriodSeconds 1, 작은 requests·limits.
#   노드가 하나뿐인 k3d 라서 RWO PVC 를 Pod 둘이 같이 붙여도 된다(여러 노드면 5 의 두 번째 Pod 가 다른 노드에 가면 안 될 수 있다).
# 퀴즈: Secret 이 다른 네임스페이스에 있으면(선택형, 로컬에서 확인), create secret 의 종류(채우기), HTTPS 로 새 호스트를 여는 순서.
# 학습자 셸의 기본 네임스페이스는 세션 네임스페이스($NS)다. 체크는 -n "$NS" 를 붙여 확실히 본다. traefik 은 몇 초 뒤에 새 Ingress·Secret 을 집어 들어서 체크는 몇 번 다시 시도한다.

K = 'kubectl -n "$NS"'
def kk(s): return s.replace('@K', K)

RES = '{requests: {cpu: 10m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

CLEAN = kk(r"""rm -rf /tmp/certs /tmp/*.sh /tmp/*.yaml /tmp/*.txt /tmp/.t764_*
@K delete ingress,svc,deploy,secret,job --all --ignore-not-found --wait=false >/dev/null 2>&1
for i in $(seq 1 40); do @K delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; [ -z "$(@K get pod -o name 2>/dev/null)" ] && break; sleep 1; done
@K delete pvc --all --ignore-not-found --wait=false >/dev/null 2>&1
for i in $(seq 1 40); do [ -z "$(@K get pvc -o name 2>/dev/null)" ] && break; sleep 1; done
""")

CERTS = kk(r"""mkdir -p /tmp/.t764_chart/templates /tmp/certs
printf 'apiVersion: v2\nname: c\nversion: 0.1.0\n' > /tmp/.t764_chart/Chart.yaml
cat > /tmp/.t764_chart/templates/c.yaml <<'EOF'
{{- $h := printf "shop-%s.example.com" .Values.ns }}
{{- $c := genSelfSignedCert $h nil (list $h) 3650 }}
apiVersion: v1
kind: ConfigMap
metadata: {name: c}
data:
  crt: {{ $c.Cert | b64enc }}
  key: {{ $c.Key | b64enc }}
EOF
helm template x /tmp/.t764_chart --set ns="$NS" > /tmp/.t764_out.yaml 2>/dev/null
awk '/^  crt:/{print $2}' /tmp/.t764_out.yaml | base64 -d > /tmp/certs/site.crt
awk '/^  key:/{print $2}' /tmp/.t764_out.yaml | base64 -d > /tmp/certs/site.key
rm -rf /tmp/.t764_chart /tmp/.t764_out.yaml
""")

# 이름·토큰으로 busybox httpd Deployment+Service 를 만든다(Service 80 → 8080). 응답은 "이름-토큰"
MKAPP = kk(r"""mkapp() { # 이름 토큰
@K apply -f - >/dev/null <<EOF
apiVersion: apps/v1
kind: Deployment
metadata: {name: $1}
spec:
  replicas: 1
  selector: {matchLabels: {app: $1}}
  template:
    metadata: {labels: {app: $1}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: c
        image: busybox:1.36
        env: [{name: TOK, value: "$2"}]
        command: ["sh", "-c", "mkdir -p /www; echo $1-\$TOK > /www/index.html; exec httpd -f -p 8080 -h /www"]
        ports: [{containerPort: 8080}]
        resources: """ + RES + r"""
---
apiVersion: v1
kind: Service
metadata: {name: $1}
spec:
  selector: {app: $1}
  ports: [{port: 80, targetPort: 8080}]
EOF
}
""")
WAIT = lambda d: kk('@K rollout status deploy/' + d + ' --timeout=90s >/dev/null 2>&1\n')

# 체크용 함수: 서버가 내미는 인증서 주체, HTTPS·HTTP 응답(노드 80·443 으로 직접, 호스트는 SNI·Host 로 지정)
FUNCS = ('SUBJ() { curl -sk -m 4 -v --connect-to "$1:443:k3d-etude-server-0:443" "https://$1/" 2>&1 | grep "subject:" | head -1 | sed "s/.*subject: //"; }; '
         'HS() { curl -sk -m 4 --connect-to "$1:443:k3d-etude-server-0:443" "https://$1$2" 2>/dev/null; }; '
         'HP() { curl -s -m 4 -H "Host: $1" "http://k3d-etude-server-0$2" 2>/dev/null; }; ')
TOKOF = lambda d: kk("@K get deploy " + d + " -o jsonpath='{.spec.template.spec.containers[0].env[0].value}' 2>/dev/null")

b = SetBuilder(764, 'k8s 인그레스 HTTPS·스토리지·서비스 연결 손연습: TLS Secret, 안 붙는 인증서·무시되는 Ingress, ReadWriteOncePod, subPathExpr, 있는 PVC 에 붙이기, 루프백 바인딩',
               '인증서와 키로 TLS Secret 을 만들어 Ingress 에 붙이고 서버가 실제로 그 인증서를 내주는지 확인하기, 기본 인증서가 나가는 Ingress 와 컨트롤러가 무시하는 Ingress(클래스·호스트 오타) 고치기, ReadWriteOncePod 볼륨 때문에 멈춘 업데이트 풀기, 한 PVC 를 Pod 마다 자기 폴더로 나눠 쓰기, 데이터가 든 PVC 를 이름 오타 때문에 못 붙인 Pod 고치기, 127.0.0.1 에서만 듣는 앱 때문에 거절되는 Service 고치기를 직접 해 봅니다.',
               'k8s', 'k8s', 8, 90, '🔐',
               [{"title": "Ingress (TLS)", "url": "https://kubernetes.io/docs/concepts/services-networking/ingress/#tls"}, {"title": "Secret (TLS 유형)", "url": "https://kubernetes.io/docs/concepts/configuration/secret/#tls-secrets"}, {"title": "접근 모드 (ReadWriteOncePod)", "url": "https://kubernetes.io/docs/concepts/storage/persistent-volumes/#access-modes"}, {"title": "볼륨 subPathExpr", "url": "https://kubernetes.io/docs/concepts/storage/volumes/#using-subpath-with-expanded-environment-variables"}, {"title": "Service", "url": "https://kubernetes.io/docs/concepts/services-networking/service/"}],
               764)

# ---------------------------------------------------------------- 1. TLS Secret 만들어 붙이기
S1 = CLEAN + "\n" + CERTS + MKAPP + 'mkapp web "$(date +%s%N)"\n' + WAIT('web') + 'true'
b.nt('인증서와 키로 HTTPS 를 여는 Ingress 만들기',
     '`/tmp/certs` 에 인증서 `site.crt` 와 키 `site.key` 가 있습니다(이 호스트 이름용으로 만들어 둔 것). 이 네임스페이스에는 Service `web`(포트 80)이 떠 있습니다.\n\n`web` 을 **HTTPS** 로 열어 주세요. 호스트 이름은 **`shop-$NS.example.com`**(`$NS` 는 지금 네임스페이스 이름, `echo shop-$NS.example.com` 으로 확인)입니다. 인증서는 위 파일로 만든 **TLS 형식(`kubernetes.io/tls`)의 Secret** 을 쓰세요. 이름은 마음대로 지어도 됩니다.\n\n컨트롤러가 Ingress 를 집어 들기까지 몇 초 걸립니다. 이 클러스터의 노드에서 HTTPS 요청을 받아 **그 인증서를 내주는지**까지 되어야 합니다.',
     'Ingress 규칙만으로는 HTTPS 가 되지 않습니다. 인증서와 키는 Secret 으로 만들어 두고, Ingress 가 그 Secret 을 가리키게 해야 합니다. `kubectl create secret --help` 와 `kubectl create ingress --help` 에서 TLS 와 관련된 부분을 찾아보세요.',
     'kubectl create secret tls shop-tls --cert=/tmp/certs/site.crt --key=/tmp/certs/site.key -n "$NS"\nkubectl create ingress shop -n "$NS" --rule="shop-$NS.example.com/*=web:80,tls=shop-tls"\nkubectl get ingress -n "$NS"    # ADDRESS 가 채워질 때까지 기다린다\nsleep 5\n# 확인: 노드의 443 으로 SNI 를 지정해 요청하면 인증서 주체가 CN=shop-$NS.example.com 으로 보인다\ncurl -sk -v --connect-to "shop-$NS.example.com:443:k3d-etude-server-0:443" "https://shop-$NS.example.com/" 2>&1 | grep -E "subject:|web-"',
     S1,
     [chk('TLS 형식의 Secret 이 있고 안의 인증서가 /tmp/certs/site.crt 와 같다',
          kk(r"""want=$(base64 /tmp/certs/site.crt | tr -d '\n'); ok=1
for c in $(@K get secret --field-selector type=kubernetes.io/tls -o jsonpath='{.items[*].data.tls\.crt}' 2>/dev/null); do [ "$c" = "$want" ] && ok=0; done; [ $ok = 0 ]""")),
      chk('Ingress 의 tls 항목이 이 호스트를 덮고 이 네임스페이스에 있는 TLS Secret 을 가리킨다',
          kk(r"""H="shop-$NS.example.com"; ok=1
for i in $(@K get ingress -o name 2>/dev/null); do
  case " $(@K get $i -o jsonpath='{.spec.rules[*].host}') " in *" $H "*) ;; *) continue;; esac
  hs=$(@K get $i -o jsonpath='{.spec.tls[*].hosts[*]}'); s=$(@K get $i -o jsonpath='{.spec.tls[*].secretName}')
  [ -n "$s" ] || continue
  case " $hs " in *" $H "*) ;; *) [ -z "$hs" ] || continue;; esac
  for n in $s; do [ "$(@K get secret $n -o jsonpath='{.type}' 2>/dev/null)" = kubernetes.io/tls ] && ok=0; done
done; [ $ok = 0 ]""")),
      chk('HTTPS 로 요청하면 준비된 인증서가 나가고 web 의 응답이 온다',
          kk(FUNCS + r"""H="shop-$NS.example.com"; T=$(""" + TOKOF('web') + r""")
for i in 1 2 3 4 5 6 7; do [ "$(SUBJ $H)" = "CN=shop-$NS.example.com" ] && [ "$(HS $H /)" = "web-$T" ] && exit 0; sleep 1; done; exit 1"""))])

# ---------------------------------------------------------------- 2. 기본 인증서가 나가는 Ingress
PEEK = r"""cat > /tmp/peek.sh <<'EOF'
#!/bin/sh
# 사용법: sh /tmp/peek.sh 호스트   (노드의 443 으로 그 호스트 이름(SNI)을 보내 서버가 내미는 인증서의 주체를 출력한다)
curl -sk -v -m 5 --connect-to "$1:443:k3d-etude-server-0:443" "https://$1/" 2>&1 | grep 'subject:'
EOF
"""
S2 = (CLEAN + "\n" + CERTS + MKAPP + 'mkapp web "$(date +%s%N)"\n' + PEEK +
      kk(r"""@K create secret generic shop-cert --from-file=/tmp/certs/site.crt --from-file=/tmp/certs/site.key >/dev/null 2>&1
@K apply -f - >/dev/null <<EOF
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata: {name: shop}
spec:
  rules:
  - host: shop-$NS.example.com
    http:
      paths:
      - {path: /, pathType: Prefix, backend: {service: {name: web, port: {number: 80}}}}
  tls:
  - hosts: [shop-$NS.example.com]
    secretName: shop-tls
EOF
""") + WAIT('web') + 'true')
b.nt('HTTPS 는 되는데 서버 기본 인증서가 나가요',
     'Ingress `shop`(호스트 `shop-$NS.example.com`)은 HTTPS 로 접속은 됩니다. 그런데 서버가 내미는 인증서가 우리 인증서(`site.crt`)가 아니라 컨트롤러의 기본 인증서입니다. `sh /tmp/peek.sh shop-$NS.example.com` 으로 인증서 주체(subject)를 볼 수 있습니다.\n\n`/tmp/certs` 에 원래 인증서 `site.crt` 와 키 `site.key` 가 있고, 이 네임스페이스에는 이 파일들로 만든 Secret 이 이미 하나 있습니다. 원인을 찾아 고치세요. 인증서 Secret 은 **TLS 형식(`kubernetes.io/tls`)** 이어야 합니다. 컨트롤러가 바뀐 설정을 집어 드는 데 몇 초 걸립니다. 서버가 내미는 인증서가 `/tmp/certs/site.crt` 의 것(주체 `CN=shop-$NS.example.com`)으로 바뀌고 `web` 의 응답이 계속 와야 합니다.',
     '`kubectl get ingress shop -o yaml` 의 tls 항목이 가리키는 것과 `kubectl get secret` 목록을 견줘 보세요. 맞춘 뒤에도 그대로라면 `kubectl describe secret` 으로 Secret 의 내용물을 살펴보세요.',
     'kubectl get ingress shop -n "$NS" -o jsonpath=\'{.spec.tls[0].secretName}\'; echo     # shop-tls\nkubectl get secret -n "$NS"                                                             # shop-cert (Opaque)\nkubectl describe secret shop-cert -n "$NS"                                             # 키 이름이 site.crt, site.key\n# 이름이 맞고 TLS 형식인 Secret 을 새로 만든다\nkubectl create secret tls shop-tls --cert=/tmp/certs/site.crt --key=/tmp/certs/site.key -n "$NS"\nsleep 5; sh /tmp/peek.sh "shop-$NS.example.com"',
     S2,
     [chk('Ingress shop 이 이 호스트의 요청을 web 으로 보낸다',
          kk(r"""[ "$(@K get ingress shop -o jsonpath='{.spec.rules[0].host} {.spec.rules[0].http.paths[0].backend.service.name}' 2>/dev/null)" = "shop-$NS.example.com web" ]""")),
      chk('Ingress 의 인증서 설정이 유효하다',
          kk(r"""s=$(@K get ingress shop -o jsonpath='{.spec.tls[0].secretName}' 2>/dev/null); [ -n "$s" ] && [ "$(@K get secret "$s" -o jsonpath='{.type}' 2>/dev/null)" = kubernetes.io/tls ]""")),
      chk('HTTPS 로 요청하면 준비된 인증서가 나가고 web 의 응답이 온다',
          kk(FUNCS + r"""H="shop-$NS.example.com"; T=$(""" + TOKOF('web') + r""")
for i in 1 2 3 4 5 6 7; do [ "$(SUBJ $H)" = "CN=shop-$NS.example.com" ] && [ "$(HS $H /)" = "web-$T" ] && exit 0; sleep 1; done; exit 1"""))])

# ---------------------------------------------------------------- 3. 컨트롤러가 무시하는 Ingress
S3 = (CLEAN + "\n" + MKAPP + 'mkapp web "$(date +%s%N)"\nmkapp docs "$(date +%s%N)"\n' +
      kk(r"""@K apply -f - >/dev/null <<EOF
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata: {name: site}
spec:
  ingressClassName: nginx
  rules:
  - host: shop-$NS.exmaple.com
    http:
      paths:
      - {path: /, pathType: Prefix, backend: {service: {name: web, port: {number: 80}}}}
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata: {name: docs}
spec:
  ingressClassName: traefik
  rules:
  - host: docs-$NS.example.com
    http:
      paths:
      - {path: /, pathType: Prefix, backend: {service: {name: docs, port: {number: 80}}}}
EOF
""") + WAIT('web') + WAIT('docs') +
      kk(r"""for i in $(seq 1 30); do [ -n "$(@K get ingress docs -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null)" ] && break; sleep 1; done
@K get ingress docs -o jsonpath='{.metadata.uid}' > /tmp/.t764_docsuid
true"""))
b.nt('만들었는데 아무도 응답하지 않는 Ingress',
     'Ingress `site` 로 `shop-$NS.example.com` 의 요청을 Service `web` 에 보내려고 만들었는데 요청하면 `404 page not found` 만 나옵니다. 같은 네임스페이스의 Ingress `docs`(`docs-$NS.example.com`)는 잘 응답합니다.\n\n`site` 만 고쳐서 `shop-$NS.example.com` 요청이 `web` 의 응답을 받게 하세요. `docs` 는 건드리지 않습니다. 컨트롤러가 바뀐 설정을 집어 드는 데 몇 초 걸립니다.',
     '`kubectl get ingress` 의 열을 두 Ingress 끼리 견줘 보세요. 정상인 쪽에만 채워지는 열이 있습니다. 그 열이 같아진 뒤에도 404 라면 요청하려는 호스트 이름과 규칙의 호스트 이름이 정말 같은지 글자 하나씩 확인하세요.',
     'kubectl get ingress -n "$NS"      # site 는 ADDRESS 가 비어 있고 CLASS 가 docs 와 다르다\nkubectl patch ingress site -n "$NS" --type=json -p "[{\\"op\\":\\"remove\\",\\"path\\":\\"/spec/ingressClassName\\"},{\\"op\\":\\"replace\\",\\"path\\":\\"/spec/rules/0/host\\",\\"value\\":\\"shop-$NS.example.com\\"}]"\nsleep 5; kubectl get ingress -n "$NS"\ncurl -s -H "Host: shop-$NS.example.com" http://k3d-etude-server-0/',
     S3,
     [chk('Ingress site 의 규칙 호스트가 요청하려는 호스트와 같다',
          kk(r"""[ "$(@K get ingress site -o jsonpath='{.spec.rules[0].host}' 2>/dev/null)" = "shop-$NS.example.com" ]""")),
      chk('Ingress site 의 ADDRESS 가 채워진다',
          kk(r"""for i in 1 2 3 4 5 6; do [ -n "$(@K get ingress site -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null)" ] && exit 0; sleep 1; done; exit 1""")),
      chk('shop-$NS.example.com 로 요청하면 web 의 응답이 오고 docs 는 그대로 동작한다',
          kk(FUNCS + r"""H="shop-$NS.example.com"; T=$(""" + TOKOF('web') + r"""); D=$(""" + TOKOF('docs') + r""")
[ "$(@K get ingress docs -o jsonpath='{.metadata.uid}' 2>/dev/null)" = "$(cat /tmp/.t764_docsuid 2>/dev/null)" ] || exit 1
for i in 1 2 3 4 5 6 7; do [ "$(HP $H /)" = "web-$T" ] && [ "$(HP docs-$NS.example.com /)" = "docs-$D" ] && exit 0; sleep 1; done; exit 1"""))])

# ---------------------------------------------------------------- 4. ReadWriteOncePod 로 멈춘 업데이트
LEDGER = r"""cat > /tmp/.t764_ledger.yaml <<'EOF'
apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: solo}
spec:
  accessModes: [ReadWriteOncePod]
  resources: {requests: {storage: 1Gi}}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: ledger}
spec:
  replicas: 1
  selector: {matchLabels: {app: ledger}}
  template:
    metadata: {labels: {app: ledger}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: c
        image: busybox:1.36
        env: [{name: POD_NAME, valueFrom: {fieldRef: {fieldPath: metadata.name}}}, {name: TOK, value: "@TOK"}]
        command: ["sh", "-c", "echo \"boot $POD_NAME $TOK\" >> /data/ledger.txt; sleep 3600"]
        volumeMounts: [{name: d, mountPath: /data}]
        resources: """ + RES + """
      volumes: [{name: d, persistentVolumeClaim: {claimName: solo}}]
EOF
"""
S4 = (CLEAN + "\n" + LEDGER + kk(r"""T=$(date +%s%N); sed "s/@TOK/$T/" /tmp/.t764_ledger.yaml | @K apply -f - >/dev/null; rm -f /tmp/.t764_ledger.yaml
@K get pvc solo -o jsonpath='{.metadata.uid}' > /tmp/.t764_uid
@K rollout status deploy/ledger --timeout=90s >/dev/null 2>&1
@K set image deploy/ledger c=busybox:1.37 >/dev/null 2>&1
for i in $(seq 1 30); do [ "$(@K get pod -l app=ledger -o name 2>/dev/null | awk 'END{print NR}')" = 2 ] && break; sleep 1; done
sleep 3
true"""))
b.nt('볼륨 때문에 새 Pod 가 뜨지 못하는 업데이트',
     'Deployment `ledger` 는 PVC `solo`(접근 모드 `ReadWriteOncePod`, 한 번에 Pod **하나만** 쓸 수 있습니다)에 장부를 적습니다. 방금 이미지를 `busybox:1.37` 로 올렸는데 업데이트가 끝나지 않고 새 Pod 가 `Pending` 입니다.\n\n**PVC 와 거기 든 장부는 그대로 두고**(지우거나 접근 모드를 바꾸지 마세요) 이 업데이트가 끝나게 고치세요. 다음에 이미지를 또 올려도 같은 이유로 멈추지 않게, **원인이 되는 Deployment 설정**을 고쳐야 합니다. 끝나면 Pod 는 하나이고 `busybox:1.37` 이어야 하며, 장부 `/data/ledger.txt` 에는 옛 Pod 가 적은 줄이 남아 새 Pod 의 줄이 이어져 있어야 합니다.',
     'Pending 인 Pod 의 `kubectl describe pod` 이벤트(또는 `PodScheduled` 조건 메시지)를 읽어 보세요. 새 Pod 가 뜨려면 옛 Pod 가 먼저 어떻게 되어 있어야 하는지, Deployment 의 업데이트 전략 설정에서 그걸 어떻게 정할 수 있는지 `kubectl explain deployment.spec.strategy` 로 찾아보세요.',
     'kubectl describe pod -n "$NS" -l app=ledger | tail -8      # ReadWriteOncePod 접근 모드를 쓰는 다른 Pod 가 이미 있다고 나온다\nkubectl patch deploy ledger -n "$NS" -p \'{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}\'\nkubectl rollout status deploy/ledger -n "$NS" --timeout=90s\nkubectl exec -n "$NS" deploy/ledger -- cat /data/ledger.txt',
     S4,
     [chk('PVC solo 는 처음 만든 그대로고 접근 모드도 ReadWriteOncePod 다',
          kk(r"""[ "$(@K get pvc solo -o jsonpath='{.metadata.uid} {.spec.accessModes[0]}' 2>/dev/null)" = "$(cat /tmp/.t764_uid 2>/dev/null) ReadWriteOncePod" ]""")),
      chk('업데이트가 새 Pod 를 못 띄워 멈추지 않도록 설정되어 있다',
          kk(r"""s=$(@K get deploy ledger -o jsonpath='{.spec.strategy.type}' 2>/dev/null); [ "$s" = Recreate ] && exit 0
[ "$s" = RollingUpdate ] || exit 1
m=$(@K get deploy ledger -o jsonpath='{.spec.strategy.rollingUpdate.maxSurge}' 2>/dev/null); [ "$m" = 0 ] || [ "$m" = "0%" ]""")),
      chk('업데이트가 끝나 Pod 하나가 busybox:1.37 로 Running 이다',
          kk(r"""for i in 1 2 3 4 5 6 7 8; do
  [ "$(@K get pod -l app=ledger -o name 2>/dev/null | awk 'END{print NR}')" = 1 ] && [ "$(@K get deploy ledger -o jsonpath='{.status.updatedReplicas} {.status.readyReplicas} {.status.replicas}' 2>/dev/null)" = "1 1 1" ] && [ "$(@K get pod -l app=ledger -o jsonpath='{.items[0].spec.containers[0].image} {.items[0].status.phase}' 2>/dev/null)" = "busybox:1.37 Running" ] && exit 0
  sleep 1; done; exit 1""")),
      chk('장부에 옛 Pod 가 적은 줄이 남고 새 Pod 의 줄이 이어져 있다',
          kk(r"""T=$(@K get deploy ledger -o jsonpath='{.spec.template.spec.containers[0].env[?(@.name=="TOK")].value}' 2>/dev/null); p=$(@K get pod -l app=ledger -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
@K exec "$p" -- cat /data/ledger.txt 2>/dev/null | awk -v t="$T" '$1=="boot" && $3==t {n[$2]=1} END{c=0; for(k in n) c++; exit !(c>=2)}'"""))])

# ---------------------------------------------------------------- 5. 한 PVC 를 Pod 마다 폴더로 나눠 쓰기
S5 = (CLEAN + "\n" + kk(r"""@K apply -f - >/dev/null <<'EOF'
apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: logs}
spec:
  accessModes: [ReadWriteOnce]
  resources: {requests: {storage: 1Gi}}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: collector}
spec:
  replicas: 2
  selector: {matchLabels: {app: collector}}
  template:
    metadata: {labels: {app: collector}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: c
        image: busybox:1.36
        env: [{name: POD_NAME, valueFrom: {fieldRef: {fieldPath: metadata.name}}}]
        command: ["sh", "-c", "echo \"$POD_NAME up\" >> /logs/app.log; sleep 3600"]
        volumeMounts: [{name: data, mountPath: /logs}]
        resources: """ + RES + r"""
      volumes: [{name: data, persistentVolumeClaim: {claimName: logs}}]
EOF
@K get pvc logs -o jsonpath='{.metadata.uid}' > /tmp/.t764_uid
@K rollout status deploy/collector --timeout=120s >/dev/null 2>&1
true"""))
b.nt('Pod 둘이 같은 로그 파일에 섞어 쓸 때',
     'Deployment `collector`(Pod 2개)는 PVC `logs` 를 `/logs` 에 붙이고 각자 시작할 때 `/logs/app.log` 에 한 줄(`Pod이름 up`)을 적습니다. 지금은 두 Pod 가 **같은 파일**을 열어 서로의 줄이 섞입니다(`kubectl exec` 로 `/logs/app.log` 를 읽어 보세요).\n\n**PVC `logs` 는 하나로 그대로 쓰면서**, 각 Pod 의 `/logs/app.log` 에는 **자기 줄만** 보이게 고치세요. 앱의 명령(`command`)은 바꾸지 않습니다. Pod 이름이 매번 달라져도 되어야 하니 이름을 손으로 적지 마세요. 수정하면 Pod 가 새로 뜨므로 `kubectl rollout status` 로 끝날 때까지 기다리세요.',
     '`kubectl explain pod.spec.containers.volumeMounts` 로 볼륨 마운트 항목에 어떤 필드들이 있는지 읽어 보세요. 앱은 이미 `POD_NAME` 환경 변수를 받고 있습니다.',
     'kubectl patch deploy collector -n "$NS" --type=json -p \'[{"op":"add","path":"/spec/template/spec/containers/0/volumeMounts/0/subPathExpr","value":"$(POD_NAME)"}]\'\nkubectl rollout status deploy/collector -n "$NS" --timeout=120s\nfor p in $(kubectl get pod -n "$NS" -l app=collector -o name); do kubectl exec -n "$NS" $p -- cat /logs/app.log; done',
     S5,
     [chk('collector 는 처음 만든 PVC logs 하나를 그대로 쓰고 Pod 마다 저장 위치가 갈린다',
          kk(r"""[ "$(@K get pvc logs -o jsonpath='{.metadata.uid}' 2>/dev/null)" = "$(cat /tmp/.t764_uid 2>/dev/null)" ] || exit 1
[ "$(@K get deploy collector -o jsonpath='{.spec.template.spec.volumes[*].persistentVolumeClaim.claimName}' 2>/dev/null)" = logs ] || exit 1
[ -n "$(@K get deploy collector -o jsonpath='{.spec.template.spec.containers[*].volumeMounts[*].subPathExpr}' 2>/dev/null)" ]""")),
      chk('collector 의 Pod 가 둘 모두 준비되어 있다',
          kk(r"""for i in 1 2 3 4 5 6 7 8; do [ "$(@K get deploy collector -o jsonpath='{.status.updatedReplicas} {.status.readyReplicas} {.status.replicas}' 2>/dev/null)" = "2 2 2" ] && [ "$(@K get pod -l app=collector -o name 2>/dev/null | awk 'END{print NR}')" = 2 ] && exit 0; sleep 1; done; exit 1""")),
      chk('각 Pod 의 /logs/app.log 에는 그 Pod 자신의 줄만 있다',
          kk(r"""n=0; for p in $(@K get pod -l app=collector -o jsonpath='{.items[*].metadata.name}' 2>/dev/null); do
  @K exec "$p" -- cat /logs/app.log 2>/dev/null | awk -v p="$p" 'NF{c++; if ($0 != p " up") bad=1} END{exit !(c>=1 && !bad)}' || exit 1; n=$((n+1)); done; [ "$n" = 2 ]"""))])

# ---------------------------------------------------------------- 6. 데이터가 든 PVC 를 이름 오타로 못 붙인 Pod
S6 = (CLEAN + "\n" + kk(r"""T=$(date +%s%N)
@K apply -f - >/dev/null <<EOF
apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: notes-data, annotations: {seed: "$T"}}
spec:
  accessModes: [ReadWriteOnce]
  resources: {requests: {storage: 1Gi}}
---
apiVersion: v1
kind: Pod
metadata: {name: seeder}
spec:
  restartPolicy: Never
  terminationGracePeriodSeconds: 1
  containers:
  - name: c
    image: busybox:1.36
    command: ["sh", "-c", "echo note-$T > /data/note.txt"]
    volumeMounts: [{name: d, mountPath: /data}]
    resources: """ + RES + r"""
  volumes: [{name: d, persistentVolumeClaim: {claimName: notes-data}}]
EOF
for i in $(seq 1 60); do [ "$(@K get pod seeder -o jsonpath='{.status.phase}' 2>/dev/null)" = Succeeded ] && break; sleep 1; done
@K delete pod seeder --grace-period=1 --wait=false >/dev/null 2>&1
@K get pvc notes-data -o jsonpath='{.metadata.uid}' > /tmp/.t764_uid
@K apply -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: notes}
spec:
  replicas: 1
  selector: {matchLabels: {app: notes}}
  template:
    metadata: {labels: {app: notes}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: c
        image: busybox:1.36
        command: ["sh", "-c", "cat /data/note.txt; sleep 3600"]
        volumeMounts: [{name: d, mountPath: /data}]
        resources: """ + RES + r"""
      volumes: [{name: d, persistentVolumeClaim: {claimName: notes-pvc}}]
EOF
for i in $(seq 1 30); do [ -n "$(@K get pod -l app=notes -o name 2>/dev/null)" ] && break; sleep 1; done
true"""))
b.nt('Pod 가 Pending 인데 PVC 는 멀쩡해 보인다',
     'Deployment `notes` 의 Pod 가 `Pending` 에서 움직이지 않습니다. 이 네임스페이스에는 PVC `notes-data` 가 `Bound` 로 있고, 거기에는 앱이 읽을 메모 파일 `/data/note.txt` 가 이미 들어 있습니다.\n\n원인을 찾아 고쳐서 Pod 가 `Running` 이 되고 **이미 들어 있던 메모를 그대로 읽게** 하세요. PVC 는 새로 만들거나 지우지 않습니다.',
     '`kubectl describe pod` 의 Events 나 Pod 의 상태 조건 메시지에 무엇이 없다고 나오는지 읽어 보세요. 그 이름이 `kubectl get pvc` 에 보이는 이름과 같은지 견줘 보세요. 이름이 없어서 멈췄다고 같은 이름의 PVC 를 만들면, 만든 PVC 는 비어 있습니다.',
     'kubectl describe pod -n "$NS" -l app=notes | tail -6     # persistentvolumeclaim "notes-pvc" not found\nkubectl get pvc -n "$NS"                                  # notes-data\nkubectl patch deploy notes -n "$NS" --type=json -p \'[{"op":"replace","path":"/spec/template/spec/volumes/0/persistentVolumeClaim/claimName","value":"notes-data"}]\'\nkubectl rollout status deploy/notes -n "$NS" --timeout=90s\nkubectl logs -n "$NS" deploy/notes',
     S6,
     [chk('PVC notes-data 는 처음 그대로고 다른 PVC 가 새로 생기지 않았다',
          kk(r"""[ "$(@K get pvc notes-data -o jsonpath='{.metadata.uid}' 2>/dev/null)" = "$(cat /tmp/.t764_uid 2>/dev/null)" ] && [ "$(@K get pvc -o name 2>/dev/null | awk 'END{print NR}')" = 1 ]""")),
      chk('notes 의 Pod 가 그 PVC 를 붙이고 Running 이다',
          kk(r"""for i in 1 2 3 4 5 6 7 8; do
  [ "$(@K get deploy notes -o jsonpath='{.spec.template.spec.volumes[*].persistentVolumeClaim.claimName}' 2>/dev/null)" = notes-data ] && [ "$(@K get deploy notes -o jsonpath='{.status.readyReplicas} {.status.replicas}' 2>/dev/null)" = "1 1" ] && [ "$(@K get pod -l app=notes -o name 2>/dev/null | awk 'END{print NR}')" = 1 ] && exit 0
  sleep 1; done; exit 1""")),
      chk('Pod 안의 /data/note.txt 가 PVC 에 처음 들어 있던 메모와 같다',
          kk(r"""t=$(@K get pvc notes-data -o jsonpath='{.metadata.annotations.seed}' 2>/dev/null); p=$(@K get pod -l app=notes -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
[ -n "$t" ] && [ "$(@K exec "$p" -- cat /data/note.txt 2>/dev/null)" = "note-$t" ]"""))])

# ---------------------------------------------------------------- 7. 루프백에만 떠 있는 앱
S7 = (CLEAN + "\n" + kk(r"""T=$(date +%s%N)
@K apply -f - >/dev/null <<EOF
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
      - name: c
        image: busybox:1.36
        env: [{name: TOK, value: "$T"}]
        command: ["sh", "-c", "mkdir -p /www; echo api-\$TOK > /www/index.html; exec httpd -f -p 127.0.0.1:8080 -h /www"]
        ports: [{containerPort: 8080}]
        resources: """ + RES + r"""
---
apiVersion: v1
kind: Service
metadata: {name: api}
spec:
  selector: {app: api}
  ports: [{port: 80, targetPort: 8080}]
---
apiVersion: v1
kind: Pod
metadata: {name: probe}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: c
    image: busybox:1.36
    command: ["sleep", "3600"]
    resources: """ + RES + r"""
EOF
""") + WAIT('api') + kk('@K wait --for=condition=Ready pod/probe --timeout=60s >/dev/null 2>&1\ntrue'))
b.nt('엔드포인트는 있는데 연결이 거절될 때',
     'Service `api`(포트 80 → 컨테이너 8080)는 Pod 를 제대로 고르고 엔드포인트도 있는데, 다른 Pod 에서 접속하면 거절됩니다. 시험용 Pod `probe` 에서 `kubectl exec probe -- wget -qO- -T 3 http://api` 를 해 보세요(`Connection refused`).\n\nService 는 그대로 두고, 앱(Deployment `api`)을 고쳐 `probe` 에서 `http://api` 로 응답이 오게 하세요. 수정하면 Pod 가 새로 뜹니다.',
     '`kubectl logs` 에는 아무 오류도 없습니다. 거절은 "그 주소와 포트에서 듣고 있는 프로세스가 없다"는 뜻입니다. 앱을 띄우는 명령이 **어느 주소에서** 연결을 받도록 되어 있는지 Deployment 의 `command` 를 읽어 보세요. 다른 Pod 가 접속하는 주소는 Pod 의 IP 입니다.',
     'kubectl exec -n "$NS" probe -- wget -qO- -T 3 http://api      # wget: can\'t connect to remote host: Connection refused\nkubectl get deploy api -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].command}\'; echo     # httpd -p 127.0.0.1:8080 : 자기 자신에게서 오는 연결만 받는다\nkubectl patch deploy api -n "$NS" --type=json -p \'[{"op":"replace","path":"/spec/template/spec/containers/0/command/2","value":"mkdir -p /www; echo api-$TOK > /www/index.html; exec httpd -f -p 8080 -h /www"}]\'\nkubectl rollout status deploy/api -n "$NS" --timeout=90s\nkubectl exec -n "$NS" probe -- wget -qO- -T 3 http://api',
     S7,
     [chk('Service api 는 처음 그대로(포트 80 → 8080)다',
          kk(r"""[ "$(@K get svc api -o jsonpath='{.spec.ports[0].port} {.spec.ports[0].targetPort}' 2>/dev/null)" = "80 8080" ]""")),
      chk('앱이 Pod 밖에서 오는 연결을 받을 수 있게 설정되어 있다',
          kk(r"""! @K get deploy api -o jsonpath='{.spec.template.spec.containers[0].command} {.spec.template.spec.containers[0].args}' 2>/dev/null | grep -qE '127\.0\.0\.1|localhost'""")),
      chk('probe Pod 에서 http://api 로 응답이 온다',
          kk(r"""T=$(""" + TOKOF('api') + r"""); [ -n "$T" ] || exit 1
for i in 1 2 3 4 5 6 7 8; do [ "$(@K exec probe -- wget -qO- -T 2 http://api 2>/dev/null)" = "api-$T" ] && [ "$(@K get pod -l app=api -o name 2>/dev/null | awk 'END{print NR}')" = 1 ] && exit 0; sleep 1; done; exit 1"""))])

# ---------------------------------------------------------------- 퀴즈
b.choice('TLS Secret 이 다른 네임스페이스에 있으면',
         'Ingress `shop` 의 `tls.secretName` 은 `shop-tls` 입니다. 그런데 `shop-tls` Secret 은 Ingress 가 있는 네임스페이스가 아니라 다른 네임스페이스에만 있습니다. 이 클러스터의 컨트롤러(traefik)에서 일어나는 일로 맞는 것은?',
         'Secret 이 어느 범위에 속하는 리소스인지, Ingress 와 어떤 관계인지 떠올려 보세요.',
         ['Ingress 와 같은 네임스페이스만 찾으므로 기본 인증서가 나간다', '클러스터 전체에서 같은 이름의 Secret 을 찾아 그 인증서를 쓴다', 'Ingress 를 만드는 순간 API 서버가 오류를 내며 곧바로 거절한다', 'kube-system 네임스페이스에서 먼저 찾아 그 인증서를 쓴다'], 0,
         'Ingress 의 `tls.secretName` 은 이름만 적고, Secret 은 **같은 네임스페이스**에서만 찾습니다. 다른 네임스페이스에만 있으면 못 찾은 것이고, 이 클러스터의 traefik 은 `TRAEFIK DEFAULT CERT` 라는 기본 인증서를 내줍니다(로컬 k3d 에서 같은 이름의 Secret 을 다른 네임스페이스에만 둬 확인). 이런 실수는 서버가 내미는 인증서를 직접 봐야 알 수 있습니다.')
b.fill('TLS 형식의 Secret 만들기', '인증서 파일 `site.crt` 와 키 파일 `site.key` 로 Ingress 가 쓸 Secret `shop-tls` 를 만들려고 합니다. 빈칸을 채우세요.', '`kubectl create secret --help` 의 하위 명령 목록에서 이름이 인증서와 가장 가까운 것을 찾아보세요.',
       'kubectl create secret {0} shop-tls --cert=site.crt --key=site.key', ['tls', 'generic', 'docker-registry', 'cert', 'ingress'], [0],
       '`kubectl create secret tls` 는 형식이 `kubernetes.io/tls` 인 Secret 을 만들고, 파일 내용을 `tls.crt`·`tls.key` 라는 키에 넣어 줍니다. `generic --from-file` 로 만들면 키 이름이 파일 이름(`site.crt`)이 되어 컨트롤러가 인증서를 못 찾습니다.')
b.order('새 호스트를 HTTPS 로 여는 순서', '새 호스트를 HTTPS 로 열려고 합니다. 인증서와 키 파일은 읽어서 이상이 없는 것을 본 **다음에만** Secret 으로 만듭니다. Ingress 는 이미 만들어 둔 Secret 의 이름을 tls 항목에 적어서 만듭니다. 컨트롤러가 Ingress 를 집어 들었다는 신호는 Ingress 를 만든 뒤에야 나타나고, 서버가 내미는 인증서는 그 신호가 보인 뒤에 확인합니다. 일어나는 순서로 놓으세요.',
         '앞 단계의 결과물을 뒤 단계가 쓰는 관계를 따라가 보세요.',
         ['`kubectl get ingress` 의 ADDRESS 칸이 채워지는 것을 본다', '`kubectl create secret tls` 로 인증서와 키를 Secret 으로 만든다', '인증서와 키 파일의 첫 줄(`BEGIN`)을 열어 형식을 확인한다', '`curl -v` 로 HTTPS 요청을 보내 서버가 내미는 인증서의 주체를 본다', 'tls 항목에 이미 만들어 둔 Secret 의 이름을 적은 Ingress 를 만든다'], [2, 1, 4, 0, 3],
         '파일을 확인하고, 그 파일로 Secret 을 만들고, 만들어 둔 Secret 의 이름을 tls 항목에 적은 Ingress 를 만듭니다. 컨트롤러가 집어 들면 ADDRESS 가 채워지고, 그다음에 curl 로 실제 인증서 주체를 확인합니다. 이름이 틀렸는지는 마지막 확인으로만 알 수 있습니다.')

if __name__ == '__main__':
    preview(b)
