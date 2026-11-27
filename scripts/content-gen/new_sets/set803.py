import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 803: 리눅스 단원 3(네트워크와 통신)의 짝 실습. 인증서·TLS 장애를 운영자가 진단하고 고치는 흐름을 컨테이너 안의 openssl s_server/s_client·curl 로 직접 해 본다.
# 비교한 기존 세트: 566(네트워크: 만료 시각 읽기·SAN 읽기·verify·s_client 검증 코드·자체 서명 만들기, 전부 "읽기"), 576(로그를 읽어 며칠 만료·curl 오류 번호),
#   117(퀴즈 한 문항), 591(TLS 종료 퀴즈), 764(k8s Ingress TLS Secret), 524(DB 접속 암호화 상태), 731(Git 의 http.sslVerify), 리눅스 쪽 터미널 928개에는 openssl 사용이 거의 없음.
# 이 세트의 과제는 전부 "고치고 실제 핸드셰이크로 확인"이다: 만료 갱신(CA 로 서명 발급), SAN 재발급, 중간 인증서 체인 내보내기, 키·인증서 짝 찾기, 사내 CA 를 시스템 신뢰 저장소에 정식 등록(-k 금지),
#   TLS 버전 실측(설정값과 실제가 다름)과 TLS 1.0/1.1 막기. 566 의 읽기 과제와 겹치지 않는다(자체 서명 만들기도 하지 않는다).
# 채점은 학습자가 쓸 수 있는 기준 파일을 쓰지 않는다: 사내 CA(인증서·키)를 이 파일에 박아 두고, 채점이 자기 서버를 띄워 실제 TLS 핸드셰이크와 이름 검증을 한다(CA 는 채점 쪽 사본으로만 믿는다).
# 서비스는 run.sh(PORT 환경변수로 포트 변경) 로 띄우며, 채점은 학습자의 run.sh 를 다른 포트로 새로 띄워 확인한다. 도메인은 *.example.internal 만 쓴다.
# 샌드박스(etude-linux, OpenSSL 3.0.2, curl 7.81): nginx 는 없어서 openssl s_server -www 가 "웹 서버" 역할. s_server 는 -cert 파일에 이어 붙인 체인을 보내지 않고 -cert_chain 이 필요하다.
# Ubuntu 22.04 의 OpenSSL 은 기본 보안 수준이 2 라서 클라이언트 쪽에서 TLS 1.0/1.1 시도 자체가 "no protocols available" 로 막힌다. 그래서 버전 점검은 -cipher 'DEFAULT:@SECLEVEL=0' 가 필요하다.

CA_CRT = '''-----BEGIN CERTIFICATE-----
MIIBkzCCATmgAwIBAgIBATAKBggqhkjOPQQDAjAwMRowGAYDVQQDDBFFdHVkZSBJ
bnRlcm5hbCBDQTESMBAGA1UECgwJRXR1ZGUgTGFiMCAXDTI2MDEwMTAwMDAwMFoY
DzIxMjYwMTAxMDAwMDAwWjAwMRowGAYDVQQDDBFFdHVkZSBJbnRlcm5hbCBDQTES
MBAGA1UECgwJRXR1ZGUgTGFiMFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEgqzn
NAYAWQC0rN6O07Oc5vSgbBigfD3IxUspr9HYsd5NEYyZQpm4Axg8pe5c/ozrfay1
XtE3T2qdUNocyi1fGaNCMEAwDwYDVR0TAQH/BAUwAwEB/zAOBgNVHQ8BAf8EBAMC
AQYwHQYDVR0OBBYEFHVRj5P52nGiTYgQPNYD44+OdPzJMAoGCCqGSM49BAMCA0gA
MEUCIBXmZZyx5LwLWEaKdaIiYVSCoz5kfUS/W2YhEdp2Df1hAiEA/zXkVVFBgwX+
vVpPravwJjc4zNQZ6OlZsmi3dbRPiSE=
-----END CERTIFICATE-----

'''
CA_KEY = '''-----BEGIN EC PRIVATE KEY-----
MHcCAQEEICR1kY4TgqFCqIUDWWO+gWtb1fyosg/bdbyj30Dl4/p8oAoGCCqGSM49
AwEHoUQDQgAEgqznNAYAWQC0rN6O07Oc5vSgbBigfD3IxUspr9HYsd5NEYyZQpm4
Axg8pe5c/ozrfay1XtE3T2qdUNocyi1fGQ==
-----END EC PRIVATE KEY-----

'''

HEREDOC_CA_CRT = "cat > $W/ca.crt <<'EOF'\n" + CA_CRT + "EOF\n"
HEREDOC_CA_KEY = "cat > $W/ca.key <<'EOF'\n" + CA_KEY + "EOF\n"

# ---------- 채점용 도구 (각 체크가 앞에 붙여 쓴다) ----------
# W: 임시 폴더(채점이 끝나면 지운다), srv: 새 프로세스 그룹으로 서버를 띄우고 포트가 열릴 때까지 최대 3초 기다린다, hs: 사내 CA 로 이름까지 검증하는 핸드셰이크
SL = ("W=$(mktemp -d); : > $W/pids\n"
      "cleanup() { for p in $(cat $W/pids 2>/dev/null); do /bin/kill -KILL -- -$p 2>/dev/null; done; rm -rf $W; }\n"
      "trap cleanup EXIT\n"
      + HEREDOC_CA_CRT +
      "srv() { p=$1; shift; PORT=$p perl -e 'setpgrp(0,0); exec @ARGV' \"$@\" >/dev/null 2>&1 </dev/null & pid=$!; echo $pid >> $W/pids; i=0\n"
      "  while [ $i -lt 30 ]; do nc -z 127.0.0.1 $p 2>/dev/null && return 0; kill -0 $pid 2>/dev/null || return 1; sleep 0.1; i=$((i+1)); done; return 1; }\n"
      "hs() { p=$1; n=$2; shift 2; timeout 6 openssl s_client -connect 127.0.0.1:$p -servername $n -CAfile $W/ca.crt -verify_hostname $n -verify_return_error \"$@\" </dev/null >$W/hs.out 2>&1\n"
      "  grep -q '^New, TLSv' $W/hs.out && grep -q 'Verify return code: 0 (ok)' $W/hs.out; }\n")
# 채점이 CA 키로 잎 인증서를 직접 만들어야 할 때
SLK = (SL + HEREDOC_CA_KEY +
       "printf '[ca]\\ndefault_ca=d\\n[d]\\ndatabase=%s/db.txt\\nnew_certs_dir=%s\\nserial=%s/serial\\ndefault_md=sha256\\npolicy=p\\nunique_subject=no\\n[p]\\ncommonName=supplied\\n' $W $W $W > $W/ca.cnf; : > $W/db.txt; echo 01 > $W/serial\n"
      "sign() { openssl ca -batch -config $W/ca.cnf -cert ${4:-$W/ca.crt} -keyfile ${5:-$W/ca.key} -in $1 -out $2 -startdate $(date -u -d '1 day ago' +%Y%m%d%H%M%SZ) -days ${6:-90} -extfile $3 -notext >/dev/null 2>&1; }\n"
      "mk() { openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $1.key -out $W/m.csr -subj \"/CN=$2\" 2>/dev/null\n"
      "  printf 'basicConstraints=CA:FALSE\\nsubjectAltName=%s\\n' \"$3\" > $W/m.ext\n"
      "  sign $W/m.csr $1.crt $W/m.ext $4 $5; }\n")

# ---------- 설정용 도구 (setup 이 쓴다) ----------
CLEAN = "pkill -x openssl 2>/dev/null; sleep 0.3; rm -rf /srv/lab /tmp/*.txt /tmp/*.csr /tmp/*.ext; mkdir -p /srv/lab/pki /srv/lab/svc"
SU = ("W=$(mktemp -d)\n" + HEREDOC_CA_CRT + HEREDOC_CA_KEY +
      "printf '[ca]\\ndefault_ca=d\\n[d]\\ndatabase=%s/db.txt\\nnew_certs_dir=%s\\nserial=%s/serial\\ndefault_md=sha256\\npolicy=p\\nunique_subject=no\\n[p]\\ncommonName=supplied\\n' $W $W $W > $W/ca.cnf; : > $W/db.txt; echo 01 > $W/serial\n"
      "sign() { openssl ca -batch -config $W/ca.cnf -cert ${4:-$W/ca.crt} -keyfile ${5:-$W/ca.key} -in $1 -out $2 -startdate $(date -u -d '1 day ago' +%Y%m%d%H%M%SZ) -days ${6:-90} -extfile $3 -notext >/dev/null 2>&1; }\n"
      "mk() { openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $1.key -out $W/m.csr -subj \"/CN=$2\" 2>/dev/null\n"
      "  printf 'basicConstraints=CA:FALSE\\nsubjectAltName=%s\\n' \"$3\" > $W/m.ext\n"
      "  sign $W/m.csr $1.crt $W/m.ext $4 $5; }\n" +
      "mold() { openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $1.key -out $W/m.csr -subj \"/CN=$2\" 2>/dev/null\n"
      "  printf 'basicConstraints=CA:FALSE\\nsubjectAltName=%s\\n' \"$3\" > $W/m.ext\n"
      "  openssl ca -batch -config $W/ca.cnf -cert $W/ca.crt -keyfile $W/ca.key -in $W/m.csr -out $1.crt -startdate 20250101000000Z -enddate 20260301000000Z -extfile $W/m.ext -notext >/dev/null 2>&1; }\n")
PUBCA = "cp $W/ca.crt /srv/lab/pki/ca.crt\n"
PRIVCA = "cp $W/ca.crt /srv/lab/pki/ca.crt; cp $W/ca.key /srv/lab/pki/ca.key; chmod 600 /srv/lab/pki/ca.key\n"

def runsh(path, line):
    return f"cat > {path} <<'EOF'\n#!/bin/sh\n{line}\nEOF\n"

def live(path):
    return f"setsid sh {path} </dev/null >/dev/null 2>&1 &\nsleep 0.8\n"

# ---------- 과제별 setup ----------
EXP = CLEAN + "\n" + SU + PRIVCA + "mkdir -p /srv/lab/svc/web\n" \
    + "mold /srv/lab/svc/web/server web.example.internal 'DNS:web.example.internal,DNS:web-admin.example.internal'\n" \
    + runsh('/srv/lab/svc/web/run.sh', 'exec openssl s_server -accept ${PORT:-8441} -cert /srv/lab/svc/web/server.crt -key /srv/lab/svc/web/server.key -www') \
    + "rm -rf $W\n" + live('/srv/lab/svc/web/run.sh')

SANX = CLEAN + "\n" + SU + PRIVCA + "mkdir -p /srv/lab/svc/api\n" \
    + "mk /srv/lab/svc/api/server api.example.internal 'DNS:api-old.example.internal'\n" \
    + runsh('/srv/lab/svc/api/run.sh', 'exec openssl s_server -accept ${PORT:-8442} -cert /srv/lab/svc/api/server.crt -key /srv/lab/svc/api/server.key -www') \
    + "sed -i '/example.internal/d' /etc/hosts; echo '127.0.0.1 api.example.internal api-v2.example.internal api-old.example.internal' >> /etc/hosts\n" \
    + "rm -rf $W\n" + live('/srv/lab/svc/api/run.sh')

CHAIN = CLEAN + "\n" + SU + PUBCA + "mkdir -p /srv/lab/svc/shop; cp $W/ca.crt /srv/lab/pki/root-ca.crt; rm -f /srv/lab/pki/ca.crt\n" \
    + "printf 'basicConstraints=critical,CA:TRUE,pathlen:0\\nkeyUsage=critical,keyCertSign,cRLSign\\n' > $W/i.ext\n" \
    + "openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/i.key -out $W/i.csr -subj '/O=Etude Lab/CN=Etude Issuing CA' 2>/dev/null\n" \
    + "sign $W/i.csr /srv/lab/svc/shop/intermediate.crt $W/i.ext '' '' 3650\n" \
    + "mk /srv/lab/svc/shop/leaf shop.example.internal 'DNS:shop.example.internal' /srv/lab/svc/shop/intermediate.crt $W/i.key\n" \
    + runsh('/srv/lab/svc/shop/run.sh', 'exec openssl s_server -accept ${PORT:-8445} -cert /srv/lab/svc/shop/leaf.crt -key /srv/lab/svc/shop/leaf.key -www') \
    + "sed -i '/example.internal/d' /etc/hosts; echo '127.0.0.1 shop.example.internal' >> /etc/hosts\n" \
    + "rm -rf $W\n" + live('/srv/lab/svc/shop/run.sh')

KEYMM = CLEAN + "\n" + SU + "mkdir -p /srv/lab/svc/mail /srv/lab/keys-archive\numask 022\n" \
    + "r=$(od -An -N1 -tu1 /dev/urandom | tr -d ' '); r=$((r % 5)); i=0\n" \
    + "for n in 2024-03 2024-09 2025-02 2025-08 2025-11; do openssl genrsa -out /srv/lab/keys-archive/$n.key 2048 2>/dev/null; if [ $i -eq $r ]; then cp /srv/lab/keys-archive/$n.key $W/good.key; fi; i=$((i+1)); done\n" \
    + "openssl genrsa -out /srv/lab/svc/mail/server.key 2048 2>/dev/null\n" \
    + "openssl req -new -key $W/good.key -subj '/CN=mail.example.internal' -out $W/m.csr 2>/dev/null\n" \
    + "printf 'basicConstraints=CA:FALSE\\nsubjectAltName=DNS:mail.example.internal\\n' > $W/m.ext\n" \
    + "sign $W/m.csr /srv/lab/svc/mail/server.crt $W/m.ext\n" \
    + "chmod 644 /srv/lab/svc/mail/server.key /srv/lab/svc/mail/server.crt /srv/lab/keys-archive/*.key\n" \
    + runsh('/srv/lab/svc/mail/run.sh', 'exec openssl s_server -accept ${PORT:-8444} -cert /srv/lab/svc/mail/server.crt -key /srv/lab/svc/mail/server.key -www') \
    + "rm -rf $W\n"

TRUST = CLEAN + "\n" + SU + "mkdir -p /srv/lab/svc/api-live\n" \
    + "rm -f /usr/local/share/ca-certificates/*; update-ca-certificates --fresh >/dev/null 2>&1\n" \
    + "cp $W/ca.crt /srv/lab/pki/internal-ca.pem\n" \
    + "mk /srv/lab/svc/api-live/server billing.example.internal 'DNS:billing.example.internal'\n" \
    + runsh('/srv/lab/svc/api-live/run.sh', 'exec openssl s_server -accept ${PORT:-8446} -cert /srv/lab/svc/api-live/server.crt -key /srv/lab/svc/api-live/server.key -www') \
    + "sed -i '/example.internal/d' /etc/hosts; echo '127.0.0.1 billing.example.internal' >> /etc/hosts\n" \
    + "rm -rf $W\n" + live('/srv/lab/svc/api-live/run.sh')

# 서버 네 대: 실행 옵션에 적힌 값과 실제 동작이 다르다(8462 는 TLSv1 부터라고 적었지만 기본 보안 수준 때문에 1.2 부터 받는다)
VERS = CLEAN + "\n" + SU + "mkdir -p /srv/lab/svc/tls\n" \
    + "mk /srv/lab/svc/tls/server tls.example.internal 'DNS:tls.example.internal'\n" \
    + "cd /srv/lab/svc/tls\n" \
    + "for spec in '8461|-min_protocol TLSv1 -cipher DEFAULT:@SECLEVEL=0' '8462|-min_protocol TLSv1' '8463|-min_protocol TLSv1.1 -cipher DEFAULT:@SECLEVEL=0' '8464|-min_protocol TLSv1.3'; do\n" \
    + "  p=${spec%%|*}; o=${spec#*|}\n" \
    + "  setsid openssl s_server -accept $p -cert /srv/lab/svc/tls/server.crt -key /srv/lab/svc/tls/server.key -www $o </dev/null >/dev/null 2>&1 &\n" \
    + "done\nrm -rf $W\nsleep 1\n"

LEGACY = CLEAN + "\n" + SU + "mkdir -p /srv/lab/svc/legacy\n" \
    + "mk /srv/lab/svc/legacy/server legacy.example.internal 'DNS:legacy.example.internal'\n" \
    + runsh('/srv/lab/svc/legacy/run.sh', "exec openssl s_server -accept ${PORT:-8470} -cert /srv/lab/svc/legacy/server.crt -key /srv/lab/svc/legacy/server.key -www -min_protocol TLSv1 -cipher 'DEFAULT:@SECLEVEL=0'") \
    + "rm -rf $W\n" + live('/srv/lab/svc/legacy/run.sh')

NOTE_PORT = '(점검은 서비스를 `PORT=포트번호 sh run.sh` 로 다른 포트에 새로 띄워 접속해 봅니다. 이미 떠 있는 서버를 재시작하는 것은 선택이지만 실제 운영에서는 해야 하는 일입니다.)'

b = SetBuilder(803, '인증서·TLS 장애 대응: 만료 갱신, 이름(SAN) 재발급, 중간 인증서 체인, 키 불일치, 사내 CA 신뢰, TLS 버전 점검',
               '사내 서비스에 접속이 TLS 오류로 거절될 때 원인을 찾아 고치는 실습입니다. 만료된 서버 인증서를 사내 CA 로 다시 발급하고, 접속 이름이 빠진 인증서를 SAN 을 넣어 다시 만들고, 중간 인증서를 함께 내보내고, 개인 키와 인증서의 짝을 찾고, 검증을 끄지 않고 사내 CA 를 시스템에 정식 등록하고, 서버가 실제로 받아 주는 TLS 버전을 직접 접속해 확인하고 옛 버전을 막습니다. 채점은 실제 TLS 핸드셰이크와 이름 검증으로 합니다.',
               'linux', '리눅스', 3, 90, '🔐',
               [{"title": "openssl x509 / req / s_client", "url": "https://docs.openssl.org/3.0/man1/openssl/"},
                {"title": "curl 의 SSL 인증서 검증", "url": "https://curl.se/docs/sslcerts.html"},
                {"title": "update-ca-certificates (Debian ca-certificates)", "url": "https://manpages.debian.org/stable/ca-certificates/update-ca-certificates.8.en.html"}], 803)

# 1 만료
b.nt('어제까지 되던 사내 웹 서비스가 certificate has expired 로 거절된다',
     '사내 웹 서비스(`/srv/lab/svc/web/run.sh` 가 띄우며 기본 포트 8441, 지금도 떠 있음)에 클라이언트가 접속하면 `certificate has expired` 로 거절됩니다. 서버 인증서를 **갱신**해 주세요.\n\n'
     '- 우리 내부 CA: 인증서 `/srv/lab/pki/ca.crt`, 키 `/srv/lab/pki/ca.key`\n'
     '- 서비스가 읽는 인증서(`/srv/lab/svc/web/server.crt`)가 **내부 CA 로 서명된** 새 인증서여야 합니다\n'
     '- 예전 인증서에 들어 있던 **접속 이름은 하나도 빠지지 않게** 유지하세요\n'
     '- 유효 기간은 지금부터 **30일 이상** 남아야 합니다\n\n' + NOTE_PORT,
     '지금 서버가 내미는 인증서를 직접 열어 유효 기간과 이름 목록을 읽어 보세요. 새 인증서는 서명 요청서를 만들어 CA 에 서명받는 순서로 만듭니다. 서명하는 쪽 명령은 요청서를 입력으로 받아 CA 인증서·키로 서명합니다.',
     "cd /srv/lab/svc/web\nopenssl x509 -in server.crt -noout -dates -ext subjectAltName\nopenssl req -new -key server.key -subj '/CN=web.example.internal' -out /tmp/web.csr\nprintf 'subjectAltName=DNS:web.example.internal,DNS:web-admin.example.internal\\n' > /tmp/web.ext\nopenssl x509 -req -in /tmp/web.csr -CA /srv/lab/pki/ca.crt -CAkey /srv/lab/pki/ca.key -CAcreateserial -days 90 -extfile /tmp/web.ext -out server.crt\nopenssl x509 -in server.crt -noout -dates\n"
     "pkill -x openssl; sleep 0.5; setsid sh /srv/lab/svc/web/run.sh </dev/null >/dev/null 2>&1 &\n\n# 같은 키로 갱신했다. 이름 목록(SAN)은 옛 인증서에서 읽어 그대로 넣는다. 갱신 뒤에는 서비스를 다시 띄워야 새 인증서가 나간다",
     EXP,
     [chk('서비스를 새로 띄우면 예전 이름 모두 내부 CA 검증을 통과한다',
          SL + "srv 19101 sh /srv/lab/svc/web/run.sh || exit 1\nhs 19101 web.example.internal && hs 19101 web-admin.example.internal"),
      chk('그때 내미는 인증서의 만료까지 30일 이상 남아 있다',
          SL + "srv 19102 sh /srv/lab/svc/web/run.sh || exit 1\ntimeout 6 openssl s_client -connect 127.0.0.1:19102 </dev/null 2>/dev/null > $W/o.txt; openssl x509 -in $W/o.txt -noout -checkend 2592000 >/dev/null")])

# 2 SAN
b.nt('접속 이름이 인증서에 없다며 거절된다',
     '`api.example.internal` 로 접속하는 클라이언트가 `no alternative certificate subject name matches target host name` 으로 거절됩니다. 서비스는 `/srv/lab/svc/api/run.sh`(기본 포트 8442, 지금 떠 있음)이고 `/etc/hosts` 에는 이름이 이미 `127.0.0.1` 로 등록되어 있습니다. 예: `curl --cacert /srv/lab/pki/ca.crt https://api.example.internal:8442/`\n\n'
     '서버 인증서를 **다시 발급**해 `/srv/lab/svc/api/server.crt` 에 두세요. 클라이언트는 아래 이름으로 접속합니다.\n'
     '- `api.example.internal`\n- `api-v2.example.internal`\n- `api-old.example.internal` (아직 옛 클라이언트가 씀)\n\n'
     '내부 CA 는 `/srv/lab/pki/ca.crt` · `/srv/lab/pki/ca.key` 입니다. 서비스는 기존 키 파일을 그대로 써도 되고 새로 만들어도 됩니다.\n\n' + NOTE_PORT,
     '지금 인증서의 CN 과 SAN 을 각각 읽어 비교해 보세요. 이름을 확인하는 쪽은 둘 중 어느 쪽을 볼까요? 새 인증서에는 이름 목록을 확장 설정으로 넣어 서명합니다.',
     "cd /srv/lab/svc/api\nopenssl x509 -in server.crt -noout -subject -ext subjectAltName\nopenssl req -new -key server.key -subj '/CN=api.example.internal' -out /tmp/api.csr\nprintf 'subjectAltName=DNS:api.example.internal,DNS:api-v2.example.internal,DNS:api-old.example.internal\\n' > /tmp/api.ext\nopenssl x509 -req -in /tmp/api.csr -CA /srv/lab/pki/ca.crt -CAkey /srv/lab/pki/ca.key -CAcreateserial -days 90 -extfile /tmp/api.ext -out server.crt\nopenssl x509 -in server.crt -noout -ext subjectAltName\n"
     "pkill -x openssl; sleep 0.5; setsid sh /srv/lab/svc/api/run.sh </dev/null >/dev/null 2>&1 &\n\n# 서버 인증서의 이름 검사는 SAN 목록으로 한다. SAN 이 있으면 CN 은 보지 않으므로 CN 이 맞아도 SAN 에 없는 이름은 거절된다. 이름을 모두 SAN 에 넣어 다시 서명한다",
     SANX,
     [chk('서비스를 새로 띄우면 세 이름 모두 이름 검증까지 통과한다',
          SL + "srv 19201 sh /srv/lab/svc/api/run.sh || exit 1\nhs 19201 api.example.internal && hs 19201 api-v2.example.internal && hs 19201 api-old.example.internal"),
      chk('새 이름으로 curl 요청이 정상 응답을 받는다',
          SL + "srv 19202 sh /srv/lab/svc/api/run.sh || exit 1\n[ \"$(curl -sS --cacert $W/ca.crt --resolve api-v2.example.internal:19202:127.0.0.1 -o /dev/null -w '%{http_code}' https://api-v2.example.internal:19202/ 2>/dev/null)\" = 200 ]")])

# 3 중간 인증서
b.nt('unable to get local issuer certificate: 클라이언트는 루트 CA 를 믿는데도 실패한다',
     '`https://shop.example.internal:8445/`(`/srv/lab/svc/shop/run.sh`, 지금 떠 있음)에 접속하면 `unable to get local issuer certificate` 로 실패합니다. `/etc/hosts` 에는 이름이 이미 등록되어 있습니다.\n\n'
     '클라이언트는 **루트 CA**(`/srv/lab/pki/root-ca.crt`)만 믿고 있고 이것은 바꾸지 않습니다. 서버 인증서(`leaf.crt`)는 **중간 CA**(`intermediate.crt`)가 발급했고, 중간 CA 인증서는 루트가 서명한 것입니다. 모두 `/srv/lab/svc/shop/` 에 있습니다.\n\n'
     '서버가 **클라이언트가 검증을 끝낼 수 있게** 서비스 설정(`run.sh`)을 고치세요. 클라이언트 쪽 설정이나 인증서 파일 자체는 건드릴 필요가 없습니다.\n\n' + NOTE_PORT,
     '지금 서버가 접속 때 보내는 인증서가 몇 개인지 먼저 확인해 보세요. 서버가 나머지 한 단계를 채워 보내도록 시작 스크립트의 서버 옵션을 찾아보세요(서버가 보내는 인증서 목록을 늘리는 옵션을 도움말에서 찾아보세요).',
     "openssl s_client -connect 127.0.0.1:8445 -servername shop.example.internal -showcerts </dev/null 2>/dev/null | grep -c 'BEGIN CERTIFICATE'\n"
     "cat > /srv/lab/svc/shop/run.sh <<'EOF'\n#!/bin/sh\nexec openssl s_server -accept ${PORT:-8445} -cert /srv/lab/svc/shop/leaf.crt -key /srv/lab/svc/shop/leaf.key -cert_chain /srv/lab/svc/shop/intermediate.crt -www\nEOF\n"
     "pkill -x openssl; sleep 0.5; setsid sh /srv/lab/svc/shop/run.sh </dev/null >/dev/null 2>&1 &\nsleep 1\ncurl -sS --cacert /srv/lab/pki/root-ca.crt -o /dev/null -w '%{http_code}\\n' https://shop.example.internal:8445/\n\n# 서버는 자기 인증서와 함께 중간 인증서도 보내야 한다. 클라이언트가 가진 것은 루트뿐이라 중간 인증서를 서버에서 받지 못하면 발급자를 찾지 못한다. 브라우저는 모자란 중간 인증서를 스스로 채우기도 하지만 curl·openssl 은 그러지 않는다",
     CHAIN,
     [chk('루트 CA 만 믿는 클라이언트가 새로 띄운 서비스의 검증을 통과한다',
          SL + "srv 19301 sh /srv/lab/svc/shop/run.sh || exit 1\nhs 19301 shop.example.internal"),
      chk('루트 CA 만 믿는 curl 요청이 정상 응답을 받는다',
          SL + "srv 19302 sh /srv/lab/svc/shop/run.sh || exit 1\n[ \"$(curl -sS --cacert $W/ca.crt --resolve shop.example.internal:19302:127.0.0.1 -o /dev/null -w '%{http_code}' https://shop.example.internal:19302/ 2>/dev/null)\" = 200 ]")])

# 4 키 불일치
b.nt('서비스가 시작되지 않는다: key values mismatch',
     '메일 웹 서비스(`/srv/lab/svc/mail/run.sh`)를 띄우면 `key values mismatch` 오류로 시작하지 못합니다. 누군가 개인 키를 다시 만들어 `server.key` 를 덮어쓴 뒤 인증서(`server.crt`, 내부 CA 발급)는 그대로 둔 듯합니다. 예전 개인 키들은 `/srv/lab/keys-archive/` 에 보관되어 있습니다.\n\n'
     '이 인증서와 **짝이 맞는 키**를 찾아 `/srv/lab/svc/mail/server.key` 로 되돌리세요. 개인 키 파일은 **소유자만** 읽을 수 있어야 합니다(그룹·기타 사용자는 접근 불가). 인증서는 다시 발급하지 않습니다(CA 키는 이 서버에 없습니다).\n\n' + NOTE_PORT,
     '인증서에 들어 있는 공개키와 개인 키에서 계산한 공개키(RSA 라면 modulus)가 같은지 비교하면 짝을 알 수 있습니다. 파일 이름의 날짜는 단서가 되지 않습니다. 개인 키 권한 기본값이 너무 열려 있는지도 확인하세요.',
     "cd /srv/lab/svc/mail\nwant=$(openssl x509 -in server.crt -noout -pubkey | openssl md5)\nfor k in /srv/lab/keys-archive/*.key; do if [ \"$(openssl pkey -in $k -pubout | openssl md5)\" = \"$want\" ]; then echo match: $k; cp $k /srv/lab/svc/mail/server.key; fi; done\nchmod 600 /srv/lab/svc/mail/server.key\nPORT=18444 timeout 3 sh /srv/lab/svc/mail/run.sh; echo rc=$?\n\n# 인증서의 공개키와 개인 키에서 뽑은 공개키의 해시가 같으면 한 쌍이다(RSA 면 openssl x509 -modulus 와 openssl rsa -modulus 비교도 같은 뜻). 개인 키는 600 으로 둔다",
     KEYMM,
     [chk('서비스를 새로 띄우면 이름 검증까지 통과한다',
          SL + "srv 19401 sh /srv/lab/svc/mail/run.sh || exit 1\nhs 19401 mail.example.internal"),
      chk('서비스가 쓰는 키가 인증서와 짝이고 소유자만 읽을 수 있다',
          "c=/srv/lab/svc/mail/server.crt; k=/srv/lab/svc/mail/server.key; [ -f $k ] && [ \"$(openssl x509 -in $c -noout -pubkey | openssl md5)\" = \"$(openssl pkey -in $k -pubout 2>/dev/null | openssl md5)\" ] && [ $(( 0$(stat -L -c %a $k) & 077 )) -eq 0 ]")])

# 5 신뢰
b.nt('사내 CA 가 발급한 서비스에 curl 이 SSL certificate problem 으로 실패한다',
     '이 서버에서 `curl https://billing.example.internal:8446/` 가 `SSL certificate problem: unable to get local issuer certificate` 로 실패합니다(`/etc/hosts` 에는 이미 등록됨, 서비스는 지금 떠 있음). 이 서비스는 사내 CA 가 발급한 인증서를 쓰고, 그 CA 의 인증서는 `/srv/lab/pki/internal-ca.pem` 입니다.\n\n'
     '`-k` 나 `--insecure` 같은 **검증 끄기 없이**, 이 서버의 **curl 과 openssl 이 아무 옵션 없이(기본 설정으로)** 사내 CA 가 발급한 인증서를 믿게 만드세요. 사내 CA 가 아닌 CA 가 발급한 인증서는 **여전히 거절**되어야 합니다.',
     '이 서버가 기본으로 믿는 CA 목록이 어디에 있고 어떻게 갱신하는지는 Debian 계열의 ca-certificates 패키지 설명서에 있습니다. 갱신 도구가 몇 개를 추가했다고 출력하는지 확인하세요.',
     "cp /srv/lab/pki/internal-ca.pem /usr/local/share/ca-certificates/etude-internal-ca.crt\nupdate-ca-certificates\ncurl -sS -o /dev/null -w '%{http_code}\\n' https://billing.example.internal:8446/\nopenssl s_client -connect billing.example.internal:8446 -verify_hostname billing.example.internal </dev/null 2>&1 | grep 'Verify return code'\n\n# 시스템 신뢰 목록에 넣는 정식 방법: /usr/local/share/ca-certificates/ 에 .crt 확장자로 복사하고 update-ca-certificates 를 실행한다(.pem 이름이면 무시된다). curl -k 는 모든 서버를 믿게 되어 중간자 공격에 노출된다",
     TRUST,
     [chk('curl 이 기본 설정에서 사내 CA 발급 서버는 받고 다른 CA 발급 서버는 거절한다',
          SLK + "mk $W/ok svc.example.internal 'DNS:svc.example.internal'\nopenssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/rg.key -out $W/rg.crt -days 5 -subj '/CN=Rogue CA' -addext basicConstraints=critical,CA:TRUE 2>/dev/null\nprintf 'basicConstraints=CA:FALSE\\nsubjectAltName=DNS:svc.example.internal\\n' > $W/r.ext\nopenssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/bad.key -out $W/r.csr -subj /CN=svc.example.internal 2>/dev/null\nopenssl x509 -req -in $W/r.csr -CA $W/rg.crt -CAkey $W/rg.key -CAcreateserial -days 5 -extfile $W/r.ext -out $W/bad.crt 2>/dev/null\n"
          "srv 19501 openssl s_server -accept 19501 -cert $W/ok.crt -key $W/ok.key -www || exit 1\nsrv 19502 openssl s_server -accept 19502 -cert $W/bad.crt -key $W/bad.key -www || exit 1\n"
          "c() { env -i PATH=\"$PATH\" HOME=/nonexistent curl -q -sS --resolve svc.example.internal:$1:127.0.0.1 -o /dev/null -w '%{http_code}' https://svc.example.internal:$1/ 2>/dev/null; }\n[ \"$(c 19501)\" = 200 ] && [ \"$(c 19502)\" != 200 ]"),
      chk('openssl 이 기본 설정에서 사내 CA 발급 서버는 받고 다른 CA 발급 서버는 거절한다',
          SLK + "mk $W/ok svc.example.internal 'DNS:svc.example.internal'\nopenssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/rg.key -out $W/rg.crt -days 5 -subj '/CN=Rogue CA' -addext basicConstraints=critical,CA:TRUE 2>/dev/null\nprintf 'basicConstraints=CA:FALSE\\nsubjectAltName=DNS:svc.example.internal\\n' > $W/r.ext\nopenssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/bad.key -out $W/r.csr -subj /CN=svc.example.internal 2>/dev/null\nopenssl x509 -req -in $W/r.csr -CA $W/rg.crt -CAkey $W/rg.key -CAcreateserial -days 5 -extfile $W/r.ext -out $W/bad.crt 2>/dev/null\n"
          "srv 19511 openssl s_server -accept 19511 -cert $W/ok.crt -key $W/ok.key -www || exit 1\nsrv 19512 openssl s_server -accept 19512 -cert $W/bad.crt -key $W/bad.key -www || exit 1\n"
          "o() { env -i PATH=\"$PATH\" HOME=/nonexistent timeout 6 openssl s_client -connect 127.0.0.1:$1 -servername svc.example.internal -verify_hostname svc.example.internal </dev/null >$W/o.out 2>&1; grep -q '^New, TLSv' $W/o.out && grep -q 'Verify return code: 0 (ok)' $W/o.out; }\no 19511 && ! o 19512")])

# 6 TLS 버전 실측
b.nt('서버 네 대가 받아 주는 가장 낮은 TLS 버전 확인하기',
     '이 서버의 포트 **8461, 8462, 8463, 8464** 에서 TLS 서버 네 대가 돌고 있습니다. 보안 점검표에 각 서버가 **실제로 받아 주는 가장 낮은 TLS 버전**을 적어야 합니다. 실행 옵션에 적힌 값이 아니라 **직접 접속해 본 결과**를 기준으로 합니다(서버 인증서 검증 결과는 상관없습니다).\n\n'
     '`/tmp/tls_lowest.txt` 에 한 줄에 `포트 버전` 으로, 포트 순서대로 네 줄을 저장하세요. 버전은 `1.0`, `1.1`, `1.2`, `1.3` 중 하나입니다. 예: `8465 1.2`',
     '버전을 하나씩 강제해 접속해 보고 맨 아래부터 올라가며 처음으로 성공하는 버전을 찾으세요. 실패했을 때 서버가 거절한 것인지 이 클라이언트 쪽이 시도조차 안 한 것인지 오류 메시지로 구분해야 합니다(클라이언트 기본 보안 설정 때문에 옛 버전은 서버와 무관하게 막힐 수 있습니다).',
     ": > /tmp/tls_lowest.txt\nfor p in 8461 8462 8463 8464; do\n  for v in 1.0 1.1 1.2 1.3; do\n    case $v in 1.0) o=tls1;; 1.1) o=tls1_1;; 1.2) o=tls1_2;; 1.3) o=tls1_3;; esac\n    if openssl s_client -connect 127.0.0.1:$p -$o -cipher 'DEFAULT:@SECLEVEL=0' </dev/null 2>&1 | grep -q '^New, TLSv'; then echo \"$p $v\" >> /tmp/tls_lowest.txt; break; fi\n  done\ndone\ncat /tmp/tls_lowest.txt\n\n# 기본 설정의 openssl 클라이언트는 TLS 1.0/1.1 을 시도조차 하지 않는다(no protocols available). 그 시도가 서버 거절인지 클라이언트 제한인지 구분하려면 보안 수준을 낮춰 시험한다. 8462 는 최소 버전 옵션이 TLSv1 이지만 기본 보안 수준 때문에 실제로는 1.2 부터 받는다",
     VERS,
     [chk('네 포트의 가장 낮은 버전이 실제 접속 결과와 같다',
          "f=/tmp/tls_lowest.txt; [ -s $f ] || exit 1; : > /tmp/.t6\nfor p in 8461 8462 8463 8464; do for v in 1.0 1.1 1.2 1.3; do case $v in 1.0) o=tls1;; 1.1) o=tls1_1;; 1.2) o=tls1_2;; 1.3) o=tls1_3;; esac\n  if timeout 5 openssl s_client -connect 127.0.0.1:$p -$o -cipher 'DEFAULT:@SECLEVEL=0' </dev/null 2>&1 | grep -q '^New, TLSv'; then echo \"$p $v\" >> /tmp/.t6; break; fi; done; done\n"
          "got=$(sed 's/[Tt][Ll][Ss][Vv]//' $f | awk 'NF {print $1\" \"$2}' | sort); exp=$(sort /tmp/.t6); rm -f /tmp/.t6; [ \"$(echo \"$exp\" | wc -l)\" -eq 4 ] && [ \"$got\" = \"$exp\" ]")])

# 7 TLS 1.0/1.1 막기
b.nt('감사에서 지적된 TLS 1.0·1.1 접속 허용',
     '보안 감사에서 파트너 연동 서비스(`/srv/lab/svc/legacy/run.sh`, 기본 포트 8470, 지금 떠 있음)가 **TLS 1.0 과 1.1 접속을 받아 준다**고 지적했습니다. 파트너 클라이언트는 모두 TLS 1.2 이상을 쓰므로, **1.0·1.1 접속은 거절하고 1.2·1.3 접속은 계속 정상(인증서 검증 포함)** 으로 동작하게 바꾸세요.\n\n'
     '시작 스크립트를 고쳐서 **재시작해도 유지**되게 하고, 지금 떠 있는 서비스도 새 설정으로 다시 띄우세요.\n\n(점검은 떠 있는 서비스와, `PORT=포트번호 sh run.sh` 로 다른 포트에 새로 띄운 서비스를 둘 다 확인합니다.)',
     '시작 스크립트의 서버 옵션에서 프로토콜 버전 범위와 암호 설정을 담당하는 부분을 찾아보세요. 고친 뒤에는 실제로 옛 버전 접속이 거절되는지 접속해서 확인합니다(클라이언트 쪽의 기본 제한과 구분해야 합니다).',
     "cat > /srv/lab/svc/legacy/run.sh <<'EOF'\n#!/bin/sh\nexec openssl s_server -accept ${PORT:-8470} -cert /srv/lab/svc/legacy/server.crt -key /srv/lab/svc/legacy/server.key -www -min_protocol TLSv1.2\nEOF\n"
     "pkill -x openssl; sleep 0.5; setsid sh /srv/lab/svc/legacy/run.sh </dev/null >/dev/null 2>&1 &\nsleep 1\nfor o in tls1 tls1_1 tls1_2 tls1_3; do printf '%s: ' $o; openssl s_client -connect 127.0.0.1:8470 -$o -cipher 'DEFAULT:@SECLEVEL=0' </dev/null 2>&1 | grep -m1 -E '^New, |no protocols|alert'; done\n\n# 서버 쪽 최소 버전을 1.2 로 올린다(-min_protocol TLSv1.2). 운영 서버에서는 nginx 의 ssl_protocols TLSv1.2 TLSv1.3; 같은 설정이다. 옛 버전을 허용하던 SECLEVEL=0 암호 설정도 같이 뺀다",
     LEGACY,
     [chk('떠 있는 서비스가 1.2·1.3 은 검증까지 받고 1.0·1.1 은 거절한다',
          SL + "openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/c.key -out $W/c.crt -days 2 -subj /CN=ctl 2>/dev/null\nsrv 19700 openssl s_server -accept 19700 -cert $W/c.crt -key $W/c.key -www -min_protocol TLSv1 -cipher 'DEFAULT:@SECLEVEL=0' || exit 1\n"
          "acc() { timeout 5 openssl s_client -connect 127.0.0.1:$1 -$2 -cipher 'DEFAULT:@SECLEVEL=0' </dev/null 2>&1 | grep -q '^New, TLSv'; }\nacc 19700 tls1 && acc 19700 tls1_1 || exit 1\n"
          "hs 8470 legacy.example.internal -tls1_2 -cipher 'DEFAULT:@SECLEVEL=0' && hs 8470 legacy.example.internal -tls1_3 && ! acc 8470 tls1 && ! acc 8470 tls1_1"),
      chk('run.sh 로 새로 띄운 서비스도 같다',
          SL + "openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/c.key -out $W/c.crt -days 2 -subj /CN=ctl 2>/dev/null\nsrv 19701 openssl s_server -accept 19701 -cert $W/c.crt -key $W/c.key -www -min_protocol TLSv1 -cipher 'DEFAULT:@SECLEVEL=0' || exit 1\n"
          "acc() { timeout 5 openssl s_client -connect 127.0.0.1:$1 -$2 -cipher 'DEFAULT:@SECLEVEL=0' </dev/null 2>&1 | grep -q '^New, TLSv'; }\nacc 19701 tls1 && acc 19701 tls1_1 || exit 1\n"
          "srv 19703 sh /srv/lab/svc/legacy/run.sh || exit 1\nhs 19703 legacy.example.internal -tls1_2 -cipher 'DEFAULT:@SECLEVEL=0' && hs 19703 legacy.example.internal -tls1_3 && ! acc 19703 tls1 && ! acc 19703 tls1_1")])

# 8
b.choice('브라우저에서는 열리는데 curl 만 인증서 오류가 난다',
         '같은 HTTPS 주소가 브라우저에서는 경고 없이 열리는데, 서버에서 `curl` 로 부르면 `unable to get local issuer certificate` 가 납니다. 서버 인증서는 공인 CA 의 **중간 CA** 가 발급한 것입니다. 가장 가능성이 높은 원인은?',
         '브라우저와 curl 이 "서버가 보내지 않은 인증서가 필요할 때" 각각 어떻게 대하는지 생각해 보세요.',
         ['서버가 중간 CA 인증서를 보내지 않는다', '서버 인증서의 CN 에 접속 이름이 없다', 'curl 은 HTTP/2 인증서를 읽지 못한다', '서버 인증서의 만료일이 이미 지났다'], 0,
         '서버는 자기 인증서와 함께 중간 CA 인증서를 보내야 합니다. 브라우저는 빠진 중간 인증서를 스스로 찾아 채우거나 캐시해 둔 것을 쓰는 경우가 있어 열리지만, curl·openssl 은 서버가 보낸 것과 자기 신뢰 목록만으로 체인을 만들어서 발급자를 못 찾고 실패합니다. 만료나 이름 불일치는 브라우저에서도 똑같이 경고가 나고, 그 오류 문구도 expired·no alternative name 처럼 다릅니다. 해결은 서버가 중간 인증서까지 이어 붙여(체인) 내보내는 것입니다.')
# 9
b.fill('서버가 보내는 인증서 전부 보기', '서버가 접속 때 **보낸 인증서를 전부(서버 인증서와 중간 CA 인증서까지) PEM 으로 출력**하게 하려고 합니다. 빈칸을 채우세요.', '"인증서들을 보여 줘" 라는 뜻의 영어 합성어로 시작합니다.',
       'openssl s_client -connect shop.example.internal:443 {0} </dev/null', ['-showcerts', '-servername', '-starttls', '-quiet'], [0],
       '-showcerts 는 서버가 보낸 인증서 체인 전체를 PEM 으로 보여 줍니다. 몇 개를 보냈는지 세어 중간 인증서 누락을 확인할 때 씁니다. -servername 은 SNI 로 보낼 이름(값 필요), -starttls 는 STARTTLS 프로토콜 지정(값 필요), -quiet 는 부가 출력을 줄입니다.')
# 10
b.order('운영 서버 인증서를 새 키로 갱신하는 순서',
        '운영 중인 서버의 인증서가 곧 만료되어 **새 키로 갱신**하려고 합니다. 서비스에 올리기 전에 새 인증서가 맞는지 파일 상태에서 먼저 검증하고, 서비스에 반영한 뒤에는 실제 접속으로 한 번 더 확인합니다. 올바른 순서로 놓으세요.',
        '인증서는 누가 무엇을 받아서 만드는지, 그리고 서비스를 건드리기 전과 후에 각각 무엇을 확인하는지 나눠 보세요.',
        ['openssl s_client 로 실제 접속해 서버가 내미는 인증서의 만료일을 확인한다', '새 개인 키를 만들고 그 키로 인증서 서명 요청서(CSR)를 만든다', '새 인증서가 키와 짝이 맞고 이름·만료일이 맞는지 파일로 검증한다', 'CA 가 서명 요청서에 서명해 새 인증서를 발급한다', '서비스가 새 파일을 읽도록 설정을 반영해 reload 하거나 재시작한다'], [1, 3, 2, 4, 0],
        '새 키로 서명 요청서를 만들고, CA 가 서명해 인증서를 발급하고, 서비스에 올리기 전에 파일 상태에서 키와의 짝·SAN·만료일을 검증합니다. 그다음 서비스를 reload 하고, 마지막으로 s_client 로 실제로 새 인증서가 나가는지 확인합니다. 파일만 바꾸고 서비스를 다시 읽히지 않으면 옛 인증서가 계속 나가고, 검증 없이 올리면 키 불일치로 서비스가 못 뜰 수 있습니다.')

if __name__ == '__main__':
    preview(b)
