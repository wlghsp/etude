import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 811: 리눅스 단원 3(네트워크와 통신)의 짝 실습. 인증서·TLS 오류를 "실제 출력과 상태에서 가려 내는" 연습.
# 비교한 기존 세트(DB 의 리눅스·네트워크 terminal/quiz 전체 + 형제 파일 set641~set810, 특히 566·576·117·591·803·804):
#  566(읽기: -enddate·SAN 한 이름 고르기·만료된 인증서 3개 중 찾기(-checkend 0)·verify·s_client 검증 코드·-verify_hostname 두 이름·자체 서명 만들기), 576(로그로 만료 며칠·curl 오류 번호),
#  803(고치기: 만료 갱신·SAN 재발급·중간 인증서 누락 체인·키 짝 찾기·사내 CA 시스템 등록·TLS 버전 실측·1.0/1.1 차단), 804(hosts/DNS·소켓 실패 모습·시계 틀어진 서버 찾기 — chronyc/시각 표기), 117·591(퀴즈).
# 이 세트의 새 점 (같은 도구·같은 상황이 위 세트에 없다):
#  1 와일드카드(*.) 인증서가 apex·두 단계 아래 이름에 안 걸리는 규칙을 이름 여덟 개로 직접 가르기 — 566 은 SAN 에서 이름 하나 고르기, -verify_hostname 두 이름.
#  2 시계가 틀린 클라이언트 여섯 대를 openssl verify -attime 으로 "아직 유효하지 않음/정상/만료" 로 가르기 — 804 는 서버 시계가 틀어진 것을 찾는 시각 표기·chrony. 여기는 인증서 유효 기간과 각 클라이언트 시계의 관계이고 컨테이너 시계는 바꾸지 않는다.
#  3 인증서 폴더 점검 스크립트(아직 시작 전·만료·14일 안 만료)를 만들어 채점이 새로 만든 폴더로 돌린다 — 566 은 3개 중 만료 하나(-checkend 0), -checkend 만으로는 "아직 시작 전"을 놓친다.
#  4 서버가 내는 인증서의 SHA-256 지문을 점검표와 대조해 어긋난 서버 한 대를 찾기 — x509 -fingerprint 의 기본은 SHA-1 이라는 함정. 566·803 에는 지문이 없다.
#  5 클라이언트 인증서를 요구하는 서버(상호 TLS): 후보 5개 중 받아 주는 것과 만료된 것 찾기 — 566·803 은 서버 인증서만 다룬다. 실패 모양이 서로 다른 5가지(만료·다른 CA·용도 불일치·키 불일치·정상).
#  6 중간 인증서가 만료됐는데 잎 인증서는 기간이 남은 경우(depth 1 오류)를 갱신된 중간 인증서로 체인만 바꿔 해결 — 803 은 "중간 인증서가 빠진" 경우, 갱신 과제는 잎 인증서 재발급.
#  7 자바 앱용 PKCS#12(.p12) 묶음 만들기(현재 유효한 인증서·짝 키·중간 인증서) — 다른 세트에 pkcs12 없음.
# 채점은 학습자가 바꿀 수 있는 기준 파일을 쓰지 않는다: 인증서는 이 파일에 박아 둔 루트 CA(채점 쪽 사본으로만 신뢰)로 서명되고, 증거 파일의 줄(시계 로그·지문 점검표)에는 학습자가 모르는 값으로 만든 체크섬이 붙는다.
# 샌드박스(etude-linux, OpenSSL 3.0.2, curl 7.81): faketime 없음 → 시계는 건드리지 않고 openssl verify -attime 만 쓴다. s_server -cert 는 체인을 보내지 않으므로 -cert_chain 이 필요하다.
# 측정: RSA 1024 서버 인증서는 s_server 가 "ee key too small" 로 아예 못 읽고, SHA-1 서명 인증서는 이 이미지에서 verify 가 통과해서 "약한 서명" 과제는 만들지 않았다.

ROOT_CRT = '''-----BEGIN CERTIFICATE-----
MIIBpTCCAUygAwIBAgIULw+cIGWDdPvovbRX/hOvyTRatIcwCgYIKoZIzj0EAwIw
MDEaMBgGA1UEAwwRRXR1ZGUgTGFiIFJvb3QgQ0ExEjAQBgNVBAoMCUV0dWRlIExh
YjAgFw0yNjExMjcxMDMzNTNaGA8yMTI2MTEwMzEwMzM1M1owMDEaMBgGA1UEAwwR
RXR1ZGUgTGFiIFJvb3QgQ0ExEjAQBgNVBAoMCUV0dWRlIExhYjBZMBMGByqGSM49
AgEGCCqGSM49AwEHA0IABMcjmt8RnwGsERvZfKdZQLxIHuzHDs2Wm61BEm4pwsT+
lbyolZ2YugqaLH9PDSTFHrMsvo1p2vnZw+vlVw0N7S+jQjBAMB0GA1UdDgQWBBSg
JC+5rTgdaQC0RKy8lDDHDXWf3zAPBgNVHRMBAf8EBTADAQH/MA4GA1UdDwEB/wQE
AwIBBjAKBggqhkjOPQQDAgNHADBEAiAAhbLJJb51xYAzEB0BUxBXCtJfLVJ98mb5
D+wVVeEKxgIgSFR8v+1JqBu3aAkCKiGweMy6RGIV32khu+fZuVtqROs=
-----END CERTIFICATE-----
'''
ROOT_KEY = '''-----BEGIN EC PRIVATE KEY-----
MHcCAQEEIBKJPSWWunGK8+VJYvIxi+E3PJ4r7flyYt1HaFe6/05soAoGCCqGSM49
AwEHoUQDQgAExyOa3xGfAawRG9l8p1lAvEge7McOzZabrUESbinCxP6VvKiVnZi6
Cposf08NJMUesyy+jWna+dnD6+VXDQ3tLw==
-----END EC PRIVATE KEY-----
'''

SECRET = 'etude811-ck-7d1f'   # 증거 줄 체크섬용 값 (학습자 파일에는 없다)

# ---------- setup 용 도구: 루트 CA 로 인증서를 발급한다 (끝나면 $W 를 통째로 지운다) ----------
CLEAN = "pkill -x openssl 2>/dev/null; sleep 0.3; rm -rf /srv/lab /tmp/*.txt; mkdir -p /srv/lab"
CNF = ("printf '[ca]\\ndefault_ca=d\\n[d]\\ndatabase=%s/db.txt\\nnew_certs_dir=%s\\nserial=%s/serial\\ndefault_md=sha256\\npolicy=p\\nunique_subject=no\\n[p]\\ncommonName=supplied\\n' $W $W $W > $W/ca.cnf; "
       ": > $W/db.txt; echo 01 > $W/serial\n")
FUNCS = ("D() { date -u -d \"$1\" +%Y%m%d%H%M%SZ; }\n"
         "rn() { awk -v s=$(od -An -N4 -tu4 /dev/urandom | tr -d ' ') -v n=$1 'BEGIN{srand(s); print int(rand()*n)}'; }\n"
         "sign() { openssl ca -batch -config $W/ca.cnf -cert ${6:-$W/root.crt} -keyfile ${7:-$W/root.key} -in $1 -out $2 -startdate $4 -enddate $5 -extfile $3 -notext >/dev/null 2>&1; }\n"
         "mk() { openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $1.key -out $W/m.csr -subj \"/CN=$2\" 2>/dev/null; printf '%b\\n' \"$3\" > $W/m.ext; sign $W/m.csr $1.crt $W/m.ext $4 $5 $6 $7; }\n"
         "ck() { printf '%s' \"$1\" | sha256sum | cut -c1-8; }\n")
LEAF = "basicConstraints=CA:FALSE\\nsubjectAltName=DNS:%s"
SU = ("W=$(mktemp -d)\ncat > $W/root.crt <<'EOF'\n" + ROOT_CRT + "EOF\ncat > $W/root.key <<'EOF'\n" + ROOT_KEY + "EOF\n" + CNF + FUNCS)

# ---------- 채점용 도구: 임시 폴더 W, 서버를 새 프로세스 그룹으로 띄우는 srv, 루트 CA 사본 ----------
GR = ("W=$(mktemp -d); : > $W/pids\n"
      "cleanup() { for p in $(cat $W/pids 2>/dev/null); do /bin/kill -KILL -- -$p 2>/dev/null; done; rm -rf $W; }\n"
      "trap cleanup EXIT\ncat > $W/root.crt <<'EOF'\n" + ROOT_CRT + "EOF\n"
      "srv() { p=$1; shift; PORT=$p perl -e 'setpgrp(0,0); exec @ARGV' \"$@\" >/dev/null 2>&1 </dev/null & pid=$!; echo $pid >> $W/pids; i=0\n"
      "  while [ $i -lt 30 ]; do nc -z 127.0.0.1 $p 2>/dev/null && return 0; kill -0 $pid 2>/dev/null || return 1; sleep 0.1; i=$((i+1)); done; return 1; }\n"
      "hs() { p=$1; n=$2; shift 2; timeout 6 openssl s_client -connect 127.0.0.1:$p -servername $n -CAfile $W/root.crt -verify_hostname $n -verify_return_error \"$@\" </dev/null >$W/hs.out 2>&1\n"
      "  grep -q '^New, TLSv' $W/hs.out && grep -q 'Verify return code: 0 (ok)' $W/hs.out; }\n")
# 채점이 직접 인증서를 발급해야 할 때(루트 키 포함)
GRK = (GR + "cat > $W/root.key <<'EOF'\n" + ROOT_KEY + "EOF\n" + CNF + FUNCS)

def live(cmd):
    return f"setsid {cmd} </dev/null >/dev/null 2>&1 &\n"

WAIT = lambda ports: "for p in " + ' '.join(map(str, ports)) + "; do i=0; while [ $i -lt 40 ]; do nc -z 127.0.0.1 $p 2>/dev/null && break; sleep 0.1; i=$((i+1)); done; done\n"

b = SetBuilder(811, '인증서·TLS 오류를 출력으로 가려 내기: 와일드카드, 시계 어긋남, 점검 스크립트, 지문, 클라이언트 인증서, 만료된 중간 인증서, .p12',
               '인증서 오류를 외워서가 아니라 실제 출력에서 가려 내는 실습입니다. 와일드카드 인증서가 걸러 내는 이름을 직접 확인하고, 시계가 틀어진 클라이언트가 보는 오류를 openssl verify -attime 으로 재현하고, 아직 시작 전인 인증서까지 잡는 점검 스크립트를 만들고, 서버가 내는 인증서의 SHA-256 지문을 점검표와 대조하고, 클라이언트 인증서를 요구하는 서버에서 받아 주는 인증서를 찾고, 중간 인증서가 만료된 체인을 고치고, 자바 앱에 올릴 PKCS#12 묶음을 만듭니다. 채점은 실제 핸드셰이크와 새로 만든 인증서로 합니다.',
               'linux', '리눅스', 3, 90, '🔏',
               [{"title": "openssl x509 / verify / s_client", "url": "https://docs.openssl.org/3.0/man1/openssl/"},
                {"title": "openssl pkcs12", "url": "https://docs.openssl.org/3.0/man1/openssl-pkcs12/"},
                {"title": "RFC 6125: 서버 인증서의 이름 검증", "url": "https://www.rfc-editor.org/rfc/rfc6125"}], 811)

# ===== 1. 와일드카드 이름 가르기 =====
WILD = (CLEAN + "\nmkdir -p /srv/lab/wild\n" + SU + r'''
T=$(od -An -N3 -tx1 /dev/urandom | tr -d ' \n'); BASE=shop-$T; B=$BASE.example.internal
mk /srv/lab/wild/server "$B" "basicConstraints=CA:FALSE\nsubjectAltName=DNS:*.$B,DNS:$BASE-admin.example.internal" "$(D '1 day ago')" "$(D '+60 days')"
rm -f /srv/lab/wild/server.key
printf '%s\n' www.$B v2.api.$B $B login.$B old.eu.$B $BASE-admin.example.internal api.$B ops.$BASE-admin.example.internal > /srv/lab/wild/names.txt
rm -rf $W
''')
WILD_CHK = GR + r'''
C=/srv/lab/wild/server.crt
openssl verify -CAfile $W/root.crt $C >/dev/null 2>&1 || exit 1
B=$(openssl x509 -in $C -noout -ext subjectAltName | tr ',' '\n' | sed -n 's/.*DNS:\*\.//p' | head -n 1)
[ -n "$B" ] || exit 1
BASE=${B%%.*}
printf '%s\n' www.$B v2.api.$B $B login.$B old.eu.$B $BASE-admin.example.internal api.$B ops.$BASE-admin.example.internal > $W/names
: > $W/exp
while read n; do openssl x509 -in $C -noout -checkhost "$n" 2>/dev/null | grep -q 'does match' || echo "$n" >> $W/exp; done < $W/names
sort -u $W/exp > $W/exp2
[ -s $W/exp2 ] || exit 1
tr -d '\r ' < /srv/lab/wild/rejected.txt 2>/dev/null | sed '/^$/d' | sort -u > $W/got
cmp -s $W/exp2 $W/got
'''
b.nt('같은 인증서인데 어떤 이름으로 접속하면 이름 불일치가 난다',
     '서버 인증서 `/srv/lab/wild/server.crt` 가 `*.` 로 시작하는 이름(와일드카드)을 포함해 몇 개의 이름에 대해 발급되어 있습니다. 클라이언트들이 실제로 접속에 쓰는 이름이 `/srv/lab/wild/names.txt` 에 한 줄에 하나씩 있습니다(여덟 개).\n\n'
     '이 인증서로 **이름 검증이 통과하지 않을 이름**만 골라 `/srv/lab/wild/rejected.txt` 에 한 줄에 하나씩 저장하세요. 순서는 상관없습니다. (인증서 파일과 `names.txt` 는 고치지 않습니다.)',
     '인증서의 이름 목록을 눈으로 읽고 규칙을 추측하기보다, 이름 하나가 이 인증서에 유효한지 도구에게 직접 물어보는 방법이 있습니다. `openssl x509 -help` 에서 host 가 들어간 옵션을 찾아 보세요.',
     "cd /srv/lab/wild\nopenssl x509 -in server.crt -noout -ext subjectAltName\n: > rejected.txt\nwhile read n; do\n  if openssl x509 -in server.crt -noout -checkhost \"$n\" | grep -q 'NOT match'; then echo \"$n\" >> rejected.txt; fi\ndone < names.txt\ncat rejected.txt\n\n"
     "# *.예시 는 딱 한 단계 아래 이름만 덮는다. 예시 자체(apex)나 두 단계 아래(a.b.예시)는 SAN 에 따로 적혀 있지 않으면 거절된다. -checkhost 는 \"does match\" 또는 \"does NOT match\" 로 답한다",
     WILD, [chk('이름 검증이 통과하지 않는 이름만 정확히 담겨 있다', WILD_CHK)])

# ===== 2. 시계 어긋남 =====
CLOCK = (CLEAN + "\nmkdir -p /srv/lab/clock\n" + SU + r'''
N=$(date +%s); nb=$((N-2400)); na=$((N+20*86400))
mk /srv/lab/clock/server ledger.example.internal "basicConstraints=CA:FALSE\nsubjectAltName=DNS:ledger.example.internal" "$(date -u -d @$nb +%Y%m%d%H%M%SZ)" "$(date -u -d @$na +%Y%m%d%H%M%SZ)"
rm -f /srv/lab/clock/server.key; cp $W/root.crt /srv/lab/clock/root.crt
awk -v s=$(od -An -N4 -tu4 /dev/urandom | tr -d ' ') -v nb=$nb -v na=$na 'BEGIN{srand(s); split("early early ok ok ok expired",a," "); for(i=6;i>1;i--){j=int(rand()*i)+1;t=a[i];a[i]=a[j];a[j]=t}
  for(i=1;i<=6;i++){ if(a[i]=="early") e=nb-300-int(rand()*40000); else if(a[i]=="ok") e=nb+600+int(rand()*864000); else e=na+600+int(rand()*1728000); printf "app-%02d %d\n", i, e }}' > $W/c.txt
{ echo '# 접속 실패 시점에 각 클라이언트가 보고한 자기 시계(epoch 초). ck= 는 수집기가 붙인 체크섬이니 고치지 마세요.'
  while read h e; do echo "$h $e ck=$(ck "$h $e ''' + SECRET + r'''")"; done < $W/c.txt; } > /srv/lab/clock/clients.log
rm -rf $W
''')
CLOCK_CHK = GR + r'''
cd /srv/lab/clock || exit 1
openssl verify -CAfile $W/root.crt server.crt >/dev/null 2>&1 || exit 1
nb=$(date -u -d "$(openssl x509 -in server.crt -noout -startdate | cut -d= -f2)" +%s)
na=$(date -u -d "$(openssl x509 -in server.crt -noout -enddate | cut -d= -f2)" +%s)
ck() { printf '%s' "$1" | sha256sum | cut -c1-8; }
: > $W/exp; n=0
grep -v '^#' clients.log > $W/log
while read h e c; do
  [ "$c" = "ck=$(ck "$h $e ''' + SECRET + r'''")" ] || exit 1
  if [ "$e" -lt "$nb" ]; then s=not-yet-valid; elif [ "$e" -gt "$na" ]; then s=expired; else s=ok; fi
  echo "$h $s" >> $W/exp; n=$((n+1))
done < $W/log
[ "$n" -eq 6 ] || exit 1
[ "$(awk '{print $1}' $W/log | sort | tr '\n' ' ')" = "app-01 app-02 app-03 app-04 app-05 app-06 " ] || exit 1
sort $W/exp > $W/exp2
awk 'NF>=2 {print $1, $2}' result.txt 2>/dev/null | sort > $W/got
[ "$(awk '{print $1}' $W/got | sort -u | wc -l)" -eq 6 ] && [ "$(wc -l < $W/got)" -eq 6 ] || exit 1
cmp -s $W/exp2 $W/got
'''
b.nt('새 인증서를 올렸는데 일부 클라이언트에서만 거절된다',
     '`ledger.example.internal` 서버에 **방금 발급한 새 인증서**(`/srv/lab/clock/server.crt`)를 올린 뒤, 클라이언트 여섯 대 중 일부만 접속에 실패했습니다. 접속이 실패한 순간 각 클라이언트가 보고한 **자기 시계**(epoch 초)가 `/srv/lab/clock/clients.log` 에 있습니다. 서버와 인증서 자체는 정상이고, 믿는 CA 는 `/srv/lab/clock/root.crt` 입니다.\n\n'
     '각 클라이언트가 **자기 시계 기준으로** 이 인증서를 어떻게 보는지 가려서 `/srv/lab/clock/result.txt` 에 한 줄에 `호스트 상태` 로 저장하세요. 상태는 `ok`(검증 통과), `not-yet-valid`(아직 유효하지 않음), `expired`(만료) 셋 중 하나입니다. 이 서버의 시계는 바꾸지 마세요(바꿀 수도 없습니다).',
     '시계를 실제로 바꾸지 않고 "그 시각이라면" 검증이 어떻게 나오는지 보는 옵션이 `openssl verify` 에 있습니다. `openssl verify -help` 에서 시각(time)과 관련된 옵션을 찾아 보세요. 같은 명령을 클라이언트 수만큼 반복하게 됩니다.',
     "cd /srv/lab/clock\n: > result.txt\ngrep -v '^#' clients.log | while read h e ck; do\n  r=$(openssl verify -CAfile root.crt -attime $e server.crt 2>&1)\n  case \"$r\" in\n    *'not yet valid'*) s=not-yet-valid ;;\n    *'has expired'*) s=expired ;;\n    *': OK'*) s=ok ;;\n    *) s=unknown ;;\n  esac\n  echo \"$h $s\" >> result.txt\ndone\ncat result.txt\n\n"
     "# -attime 은 검증에 쓸 \"현재 시각\"을 epoch 초로 바꾼다. 클라이언트 시계가 인증서 발급 시각보다 앞서 있으면 not yet valid, 너무 늦으면 has expired 가 나온다. 해결은 인증서가 아니라 그 클라이언트의 시각 동기화(NTP)다",
     CLOCK, [chk('여섯 대 모두 자기 시계 기준 검증 상태가 맞다', CLOCK_CHK)])

# ===== 3. 점검 스크립트 =====
SCAN = (CLEAN + "\nmkdir -p /srv/lab/certs\n" + SU + r'''
L='basicConstraints=CA:FALSE\nsubjectAltName=DNS:%s'
mkc() { # 이름 시작 끝
  mk $W/x "$1.example.internal" "$(printf "$L" "$1.example.internal")" "$(D "$2")" "$(D "$3")"; mv $W/x.crt /srv/lab/certs/$1.pem; rm -f $W/x.key; }
mkc intranet '100 days ago' '+200 days'
mkc mail-gw '10 days ago' '+9 days'
mkc vpn-edge '+3 hours' '+300 days'
mkc wiki '400 days ago' '2 days ago'
mkc billing '30 days ago' '+60 days'
mkc report '2 minutes ago' '+400 days'
echo 'ignore me' > /srv/lab/certs/README.txt
rm -rf $W
''')

SCAN_CHK = GRK + r'''
S=/srv/lab/certscan.sh
[ -f "$S" ] || exit 1
L='basicConstraints=CA:FALSE\nsubjectAltName=DNS:%s'
round() {
  d=$W/d$1; mkdir -p "$d"; : > $W/exp; t=$(od -An -N3 -tx1 /dev/urandom | tr -d ' \n'); i=0
  for k in expired notyet soon ok expired2 notyet2 soon2 ok2 $2; do
    i=$((i+1)); nm="h$i-$t"; [ $i -eq 3 ] && nm="web cert $t"
    case $k in
      expired) a='90 days ago'; z='1 hour ago'; f=1;; expired2) a='500 days ago'; z='40 days ago'; f=1;;
      notyet) a='+1 hour'; z='+100 days'; f=1;; notyet2) a='+20 days'; z='+400 days'; f=1;;
      soon) a='50 days ago'; z='+13 days'; f=1;; soon2) a='300 days ago'; z='+2 days'; f=1;;
      *) a='10 days ago'; z='+60 days'; f=0;;
    esac
    mk $W/x "$nm.example.internal" "$(printf "$L" "$nm.example.internal")" "$(D "$a")" "$(D "$z")"; mv $W/x.crt "$d/$nm.pem"; rm -f $W/x.key
    [ $f -eq 1 ] && echo "$nm.pem" >> $W/exp
  done
  echo 'x' > "$d/notes.txt"
  timeout 10 "$S" "$d" > $W/out 2>/dev/null </dev/null
  sort -u $W/exp > $W/e2; sed 's/[[:space:]]*$//' $W/out | sed '/^$/d' | sort -u > $W/g2
  cmp -s $W/e2 $W/g2
}
round 1 && round 2 ok
'''
b.nt('인증서 폴더에서 문제 있는 인증서만 골라 주는 점검 스크립트',
     '운영팀이 인증서 폴더를 매일 점검하려고 합니다. **`/srv/lab/certscan.sh`** 를 만들어 주세요. 폴더 경로를 첫 번째 인자로 받아, 그 폴더 바로 아래의 `*.pem` 중 아래 세 경우 중 **하나라도 해당하는** 인증서의 **파일 이름만**(경로 없이) 한 줄에 하나씩 출력합니다.\n\n'
     '- 이미 만료됐다\n- 아직 유효 기간이 시작되지 않았다\n- **14일 안에** 만료된다\n\n'
     '문제 없는 인증서는 출력하지 않습니다. 실행 권한을 주고 `/srv/lab/certscan.sh /srv/lab/certs` 로 돌려 보세요. 파일 이름에 **공백**이 있을 수 있고, `*.pem` 이 아닌 파일은 무시합니다. 채점은 이 스크립트를 **새로 만든 다른 폴더**에서도 실행합니다.',
     '`openssl x509` 의 만료 임박 확인 옵션은 "곧 만료되는가"만 답합니다. 시작 시각과 끝 시각을 각각 꺼내 `date -d` 로 초 단위로 바꿔 지금과 비교하는 방법도 있습니다. 파일 이름의 공백은 변수를 따옴표로 감싸야 안전합니다.',
     "cat > /srv/lab/certscan.sh <<'EOF'\n#!/bin/sh\n# 사용법: certscan.sh 폴더\ndir=$1\nnow=$(date +%s)\nfor f in \"$dir\"/*.pem; do\n  [ -f \"$f\" ] || continue\n  nb=$(date -u -d \"$(openssl x509 -in \"$f\" -noout -startdate | cut -d= -f2)\" +%s)\n  na=$(date -u -d \"$(openssl x509 -in \"$f\" -noout -enddate | cut -d= -f2)\" +%s)\n  if [ \"$nb\" -gt \"$now\" ] || [ \"$na\" -lt $((now + 14*86400)) ]; then\n    basename \"$f\"\n  fi\ndone\nEOF\nchmod +x /srv/lab/certscan.sh\n/srv/lab/certscan.sh /srv/lab/certs\n\n"
     "# -checkend 1209600 만으로는 \"아직 시작 전\" 인증서가 걸러지지 않는다(곧 만료되지 않는다고 답하므로). 시작 시각(notBefore)도 따로 비교해야 한다. date -d 는 openssl 이 출력하는 \"Nov 27 10:00:00 2026 GMT\" 를 읽는다",
     SCAN, [chk('새로 만든 폴더 두 곳에서 문제 있는 인증서만 정확히 나온다', SCAN_CHK)])

# ===== 4. 지문 대조 =====
PIN = (CLEAN + "\nmkdir -p /srv/lab/audit\n" + SU + r'''
L='basicConstraints=CA:FALSE\nsubjectAltName=DNS:%s'
dev=$(rn 4); i=0
{ echo '# 서비스 점검표: 포트, 이름, 등록해 둔 SHA-256 지문. ck= 는 점검표 체크섬이니 고치지 마세요.'; } > /srv/lab/audit/pins.txt
for spec in '8471 payments' '8472 inventory' '8473 auth' '8474 reports'; do
  set -- $spec; p=$1; n=$2.example.internal
  mk $W/e$i "$n" "$(printf "$L" "$n")" "$(D '10 days ago')" "$(D '+80 days')"
  mk $W/a$i "$n" "$(printf "$L" "$n")" "$(D '12 days ago')" "$(D '+78 days')"
  fp=$(openssl x509 -in $W/e$i.crt -noout -fingerprint -sha256 | sed 's/.*=//')
  echo "$p $n $fp ck=$(ck "$p $n $fp ''' + SECRET + r'''")" >> /srv/lab/audit/pins.txt
  if [ $i -eq $dev ]; then u=a$i; else u=e$i; fi
  setsid openssl s_server -accept $p -cert $W/$u.crt -key $W/$u.key -www </dev/null >/dev/null 2>&1 &
  i=$((i+1))
done
''' + WAIT([8471, 8472, 8473, 8474]) + "rm -rf $W\n")
PIN_CHK = GR + r'''
cd /srv/lab/audit || exit 1
ck() { printf '%s' "$1" | sha256sum | cut -c1-8; }
grep -v '^#' pins.txt > $W/pl; n=0; : > $W/dev
while read p name fp c; do
  [ "$c" = "ck=$(ck "$p $name $fp ''' + SECRET + r'''")" ] || exit 1
  timeout 6 openssl s_client -connect 127.0.0.1:$p </dev/null >$W/o 2>/dev/null
  cur=$(openssl x509 -in $W/o -noout -fingerprint -sha256 2>/dev/null | sed 's/.*=//')
  [ -n "$cur" ] || exit 1
  [ "$cur" = "$fp" ] || echo "$p $cur" >> $W/dev
  n=$((n+1))
done < $W/pl
[ "$n" -eq 4 ] && [ "$(wc -l < $W/dev)" -eq 1 ] || exit 1
read ep ef < $W/dev
ef=$(printf '%s' "$ef" | tr -d ':' | tr a-z A-Z)
gp=$(awk 'NR==1 {print $1}' deviant.txt 2>/dev/null)
gf=$(awk 'NR==1 {$1=""; print}' deviant.txt 2>/dev/null | tr -d ': \r\t' | tr a-z A-Z)
[ "$gp" = "$ep" ] && [ "$gf" = "$ef" ]
'''
b.nt('등록해 둔 지문과 다른 인증서를 내는 서버 한 대 찾기',
     '결제·재고·인증·리포트 서비스 네 개가 이 서버의 `127.0.0.1` 포트 **8471~8474** 에서 TLS 로 돌고 있습니다. 보안팀이 서비스마다 **등록해 둔 인증서 지문**(SHA-256)이 `/srv/lab/audit/pins.txt` 에 있습니다. 그런데 이 중 **한 서버만** 지금 점검표에 없는 인증서를 내고 있습니다(이름은 같고 CA 도 같은 정상 발급처럼 보입니다).\n\n'
     '그 서버의 **포트 번호**와, 그 서버가 **지금 내고 있는 인증서의 SHA-256 지문**을 `/srv/lab/audit/deviant.txt` 에 한 줄로 `포트 지문` 형태로 저장하세요. 지문은 콜론이 있어도 없어도, 대소문자 어느 쪽이어도 됩니다.',
     '각 포트에 접속해 서버가 내미는 인증서를 꺼내 지문을 계산하세요. 지문을 보여 주는 `openssl x509` 옵션은 해시 알고리즘을 따로 지정하지 않으면 점검표와 다른 알고리즘 값을 냅니다. 점검표가 어느 쪽인지 확인하세요.',
     "cd /srv/lab/audit\ngrep -v '^#' pins.txt | while read p name fp ck; do\n  cur=$(openssl s_client -connect 127.0.0.1:$p </dev/null 2>/dev/null | openssl x509 -noout -fingerprint -sha256 | sed 's/.*=//')\n  if [ \"$cur\" != \"$fp\" ]; then echo \"$p $cur\"; fi\ndone > deviant.txt\ncat deviant.txt\n\n"
     "# x509 -fingerprint 는 -sha256 을 붙이지 않으면 SHA-1 지문을 낸다. 점검표는 SHA-256 이라 그대로 비교하면 네 대 모두 \"다르다\" 로 나온다. 서버가 내미는 인증서는 s_client 출력에서 x509 로 바로 읽을 수 있다",
     PIN, [chk('어긋난 서버의 포트와 현재 지문이 정확하다', PIN_CHK)])

# ===== 5. 클라이언트 인증서 =====
MT = (CLEAN + "\nmkdir -p /srv/lab/mtls/clients /srv/lab/mtls/www\n" + SU + r'''
echo 'hello' > /srv/lab/mtls/www/hello.txt; cp $W/root.crt /srv/lab/mtls/client-ca.crt
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/rogue.key -out $W/rogue.crt -days 300 -subj '/CN=Partner Root CA' -addext basicConstraints=critical,CA:TRUE -addext keyUsage=critical,keyCertSign 2>/dev/null
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/s.key -out $W/s.crt -days 30 -subj /CN=mtls.example.internal -addext subjectAltName=DNS:mtls.example.internal 2>/dev/null
set -- $(awk -v s=$(od -An -N4 -tu4 /dev/urandom | tr -d ' ') 'BEGIN{srand(s); split("good expired rogue purpose keymm",a," "); for(i=5;i>1;i--){j=int(rand()*i)+1;t=a[i];a[i]=a[j];a[j]=t} for(i=1;i<=5;i++) printf "%s ", a[i]}')
i=0
for nm in batch-01 ci-runner partner-x ops-laptop reporter; do
  i=$((i+1)); eval role=\${$i}; C=/srv/lab/mtls/clients/$nm
  case $role in
    good)    mk $C "$nm" 'basicConstraints=CA:FALSE\nextendedKeyUsage=clientAuth' "$(D '30 days ago')" "$(D '+300 days')" ;;
    expired) mk $C "$nm" 'basicConstraints=CA:FALSE\nextendedKeyUsage=clientAuth' "$(D '400 days ago')" "$(D '5 days ago')" ;;
    rogue)   mk $C "$nm" 'basicConstraints=CA:FALSE\nextendedKeyUsage=clientAuth' "$(D '30 days ago')" "$(D '+300 days')" $W/rogue.crt $W/rogue.key ;;
    purpose) mk $C "$nm" 'basicConstraints=CA:FALSE\nextendedKeyUsage=serverAuth' "$(D '30 days ago')" "$(D '+300 days')" ;;
    keymm)   mk $C "$nm" 'basicConstraints=CA:FALSE\nextendedKeyUsage=clientAuth' "$(D '30 days ago')" "$(D '+300 days')"; openssl ecparam -genkey -name prime256v1 -noout -out $C.key 2>/dev/null ;;
  esac
done
cd /srv/lab/mtls/www
setsid openssl s_server -accept 8453 -cert $W/s.crt -key $W/s.key -Verify 1 -verify_return_error -CAfile $W/root.crt -WWW </dev/null >/dev/null 2>&1 &
''' + WAIT([8453]) + "cd /; rm -rf $W\n")
MT_CHK_COMMON = GRK + r'''
M=/srv/lab/mtls/clients
[ "$(ls $M/*.crt | wc -l)" -eq 5 ] || exit 1
'''
MT_OK = MT_CHK_COMMON + r'''
N=$(tr -d ' \r\n' < /srv/lab/mtls/ok.txt 2>/dev/null)
case "$N" in ''|*/*|.*) exit 1;; esac
[ -f $M/$N.crt ] && [ -f $M/$N.key ] || exit 1
mkdir $W/www; tok=t$(od -An -N6 -tx1 /dev/urandom | tr -d ' \n'); echo $tok > $W/www/t.txt
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/s.key -out $W/s.crt -days 2 -subj /CN=mtls.example.internal 2>/dev/null
cd $W/www
srv 19553 openssl s_server -accept 19553 -cert $W/s.crt -key $W/s.key -Verify 1 -verify_return_error -CAfile $W/root.crt -WWW || exit 1
timeout 8 curl -sk --cert $M/$N.crt --key $M/$N.key https://127.0.0.1:19553/t.txt > $W/body 2>/dev/null </dev/null
grep -qx "$tok" $W/body || exit 1
timeout 8 curl -sk https://127.0.0.1:19553/t.txt > $W/body2 2>/dev/null </dev/null
! grep -q "$tok" $W/body2
'''
MT_EXP = MT_CHK_COMMON + r'''
N=$(tr -d ' \r\n' < /srv/lab/mtls/expired.txt 2>/dev/null)
: > $W/exp
for c in $M/*.crt; do openssl x509 -in $c -noout -checkend 0 >/dev/null 2>&1 || basename $c .crt >> $W/exp; done
[ "$(wc -l < $W/exp)" -eq 1 ] && [ "$(cat $W/exp)" = "$N" ]
'''
b.nt('클라이언트 인증서를 내야 하는 서버에 접속하면 거절된다',
     '`127.0.0.1:8453` 의 HTTPS 서버는 접속하는 쪽도 **클라이언트 인증서**를 내야 받아 줍니다(서버가 믿는 CA 는 `/srv/lab/mtls/client-ca.crt`). 서버 인증서는 시험용이라 검증하지 않아도 됩니다(`-k`). 페이지는 `https://127.0.0.1:8453/hello.txt` 입니다.\n\n'
     '`/srv/lab/mtls/clients/` 에 받아 둔 인증서·키 쌍 다섯 개(`이름.crt` + `이름.key`)가 있고, 한 개만 이 서버가 받아 줍니다. 다음 두 가지를 저장하세요(이름은 확장자 없이, 한 줄).\n\n'
     '- `/srv/lab/mtls/ok.txt` : 서버가 받아 주는 쌍의 이름\n- `/srv/lab/mtls/expired.txt` : 그중 **유효 기간이 지난** 인증서의 이름',
     '다섯 개를 하나씩 서버에 내밀어 보면서 거절되는 모양이 서로 다른 것을 확인하세요. 클라이언트 인증서를 내는 옵션은 `curl`·`openssl s_client` 모두 있습니다. 유효 기간은 파일에서 직접 읽으면 됩니다.',
     "cd /srv/lab/mtls/clients\n: > /srv/lab/mtls/ok.txt; : > /srv/lab/mtls/expired.txt\nfor n in batch-01 ci-runner partner-x ops-laptop reporter; do\n  r=$(curl -sk --cert $n.crt --key $n.key https://127.0.0.1:8453/hello.txt 2>&1)\n  echo \"$n -> ${r:-(응답 없음)}\"\n  [ \"$r\" = hello ] && echo $n > /srv/lab/mtls/ok.txt\n  openssl x509 -in $n.crt -noout -checkend 0 >/dev/null || echo $n > /srv/lab/mtls/expired.txt\ndone\ncat /srv/lab/mtls/ok.txt /srv/lab/mtls/expired.txt\n\n"
     "# 거절 이유는 서로 다르다: 만료, 서버가 모르는 CA 가 발급, 클라이언트 용도(clientAuth)가 아님, 인증서와 키가 짝이 아님. 만료는 -checkend 0 의 종료 코드로 알 수 있다",
     MT, [chk('받아 주는 쌍을 골랐다(서버가 실제로 받아 준다)', MT_OK), chk('만료된 클라이언트 인증서 이름이 맞다', MT_EXP)])

# ===== 6. 만료된 중간 인증서 =====
WEBL = 'basicConstraints=CA:FALSE\\nsubjectAltName=DNS:portal.example.internal'
CHAIN = (CLEAN + "\nmkdir -p /srv/lab/web/renewed\n" + SU + r'''
cp $W/root.crt /srv/lab/web/root.crt
openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/i.key -out $W/i.csr -subj '/O=Etude Lab/CN=Etude Issuing CA 2' 2>/dev/null
printf 'basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n' > $W/i.ext
sign $W/i.csr /srv/lab/web/chain.pem $W/i.ext "$(D '700 days ago')" "$(D '3 days ago')"
sign $W/i.csr /srv/lab/web/renewed/intermediate.crt $W/i.ext "$(D '3 days ago')" "$(D '+1000 days')"
mk /srv/lab/web/leaf portal.example.internal ''' + "'" + WEBL + "'" + r''' "$(D '60 days ago')" "$(D '+300 days')" /srv/lab/web/renewed/intermediate.crt $W/i.key
cat > /srv/lab/web/run.sh <<'EOF'
#!/bin/sh
exec openssl s_server -accept ${PORT:-8443} -cert /srv/lab/web/leaf.crt -key /srv/lab/web/leaf.key -cert_chain /srv/lab/web/chain.pem -www
EOF
''' + live("sh /srv/lab/web/run.sh") + WAIT([8443]) + "rm -rf $W\n")
CHAIN_CHK = GR + r'''
srv 19601 sh /srv/lab/web/run.sh || exit 1
hs 19601 portal.example.internal
'''
CHAIN_LIVE = GR + r'''
hs 8443 portal.example.internal
'''
b.nt('접속하면 certificate has expired 가 나는데 서버 인증서의 기간은 남아 있다',
     '포털(`portal.example.internal`)에 접속하는 클라이언트가 `certificate has expired` 로 거절됩니다. 그런데 서버 인증서(`/srv/lab/web/leaf.crt`)의 유효 기간은 한참 남아 있습니다. 서비스는 `/srv/lab/web/run.sh` 로 띄우며 기본 포트 8443 에서 지금도 돌고 있고, 클라이언트가 믿는 루트 CA 는 `/srv/lab/web/root.crt` 입니다(바꾸지 않습니다).\n\n'
     'CA 팀이 문제가 된 중간 인증서를 **같은 키로 갱신**해 `/srv/lab/web/renewed/intermediate.crt` 에 두었습니다. **서버 인증서(leaf)는 다시 발급하지 않고**, 클라이언트가 검증을 끝낼 수 있도록 서비스를 고쳐 **재시작**하세요. (점검은 떠 있는 서비스와, `PORT=포트번호 sh run.sh` 로 다른 포트에 새로 띄운 서비스를 둘 다 접속해 확인합니다.)',
     '`openssl s_client -CAfile 루트 ... -verify_return_error` 로 접속하면 오류에 몇 번째 인증서(depth)가 문제인지 나옵니다. 서버가 체인으로 내보내는 파일이 어느 것인지는 `run.sh` 에서 확인하세요.',
     "cd /srv/lab/web\nopenssl s_client -connect 127.0.0.1:8443 -servername portal.example.internal -CAfile root.crt -verify_return_error </dev/null 2>&1 | grep -E 'depth|error|Verify return'\ncp renewed/intermediate.crt chain.pem\npkill -x openssl; sleep 0.5\nsetsid sh /srv/lab/web/run.sh </dev/null >/dev/null 2>&1 &\nsleep 1\nopenssl s_client -connect 127.0.0.1:8443 -servername portal.example.internal -CAfile root.crt -verify_return_error </dev/null 2>&1 | grep 'Verify return code'\n\n"
     "# 첫 접속에서 depth=1 의 인증서가 expired 로 나오면 잎(depth 0)이 아니라 중간 인증서의 문제다. 같은 키로 갱신한 중간 인증서는 잎의 서명과 그대로 맞으므로 잎을 다시 발급할 필요가 없고, 서버가 내보내는 체인 파일(chain.pem)만 바꾸면 된다",
     CHAIN, [chk('run.sh 로 새로 띄운 서비스가 검증을 통과한다', CHAIN_CHK), chk('지금 떠 있는 서비스(8443)도 검증을 통과한다', CHAIN_LIVE)])

# ===== 7. PKCS#12 =====
P12 = (CLEAN + "\nmkdir -p /srv/lab/p12\n" + SU + r'''
L='basicConstraints=CA:FALSE\nsubjectAltName=DNS:%s'
openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $W/i.key -out $W/i.csr -subj '/O=Etude Lab/CN=Etude Issuing CA 3' 2>/dev/null
printf 'basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n' > $W/i.ext
sign $W/i.csr /srv/lab/p12/intermediate.crt $W/i.ext "$(D '200 days ago')" "$(D '+2000 days')"
cp $W/root.crt /srv/lab/p12/root.crt
IC=/srv/lab/p12/intermediate.crt
mk $W/cur web.example.internal "$(printf "$L" web.example.internal)" "$(D '20 days ago')" "$(D '+340 days')" $IC $W/i.key
mk $W/old web.example.internal "$(printf "$L" web.example.internal)" "$(D '400 days ago')" "$(D '35 days ago')" $IC $W/i.key
mk $W/stg web-staging.example.internal "$(printf "$L" web-staging.example.internal)" "$(D '20 days ago')" "$(D '+340 days')" $IC $W/i.key
perm() { awk -v s=$(od -An -N4 -tu4 /dev/urandom | tr -d ' ') 'BEGIN{srand(s); split("cur old stg",a," "); for(i=3;i>1;i--){j=int(rand()*i)+1;t=a[i];a[i]=a[j];a[j]=t} print a[1],a[2],a[3]}'; }
set -- $(perm); cp $W/$1.crt /srv/lab/p12/cert-a.crt; cp $W/$2.crt /srv/lab/p12/cert-b.crt; cp $W/$3.crt /srv/lab/p12/cert-c.crt
set -- $(perm); cp $W/$1.key /srv/lab/p12/key-1.pem; cp $W/$2.key /srv/lab/p12/key-2.pem; cp $W/$3.key /srv/lab/p12/key-3.pem
chmod 600 /srv/lab/p12/key-*.pem
rm -rf $W
''')
P12_CHK = GR + r'''
P=/srv/lab/p12/web.p12
[ -f $P ] || exit 1
timeout 10 openssl pkcs12 -in $P -passin pass:labpass -nodes -out $W/all.pem >/dev/null 2>&1 || exit 1
[ "$(grep -c 'BEGIN .*PRIVATE KEY' $W/all.pem)" -eq 1 ] || exit 1
awk '/BEGIN .*PRIVATE KEY/{f=1} f{print} /END .*PRIVATE KEY/{f=0}' $W/all.pem > $W/key.pem
awk -v d=$W '/BEGIN CERTIFICATE/{n++} n{print > d "/c" n ".pem"}' $W/all.pem
kp=$(openssl pkey -in $W/key.pem -pubout 2>/dev/null)
[ -n "$kp" ] || exit 1
: > $W/others.pem; leaf=
for c in $W/c[0-9]*.pem; do
  if [ "$(openssl x509 -in $c -pubkey -noout 2>/dev/null)" = "$kp" ]; then leaf=$c; else
    [ "$(openssl x509 -in $c -noout -subject | sed 's/^subject= *//')" != "$(openssl x509 -in $c -noout -issuer | sed 's/^issuer= *//')" ] || exit 1
    openssl x509 -in $c >> $W/others.pem 2>/dev/null; fi
done
[ -n "$leaf" ] || exit 1
openssl x509 -in $leaf -noout -subject | grep -q 'CN *= *web\.example\.internal$' || exit 1
openssl x509 -in $leaf -noout -checkend 0 >/dev/null 2>&1 || exit 1
[ -s $W/others.pem ] || exit 1
[ "$(ls $W/c[0-9]*.pem | wc -l)" -eq 2 ] || exit 1
openssl verify -CAfile $W/root.crt -untrusted $W/others.pem $leaf >/dev/null 2>&1 || exit 1
grep -q 'friendlyName: web$' $W/all.pem
'''
b.nt('자바 앱에 올릴 인증서 묶음(.p12) 만들기',
     '자바 앱이 서버 인증서를 **PKCS#12(.p12) 파일 하나**로 받아야 합니다. `/srv/lab/p12/` 에 인증서 후보 셋(`cert-a.crt` ~ `cert-c.crt`), 개인 키 후보 셋(`key-1.pem` ~ `key-3.pem`), 중간 인증서(`intermediate.crt`), 루트(`root.crt`)가 섞여 있습니다.\n\n'
     '운영 서버 **`web.example.internal` 의 현재 유효한 인증서**와 그 **짝이 되는 개인 키**, 그리고 **중간 인증서**를 담은 `/srv/lab/p12/web.p12` 를 만드세요.\n\n'
     '- 비밀번호는 `labpass`\n- 항목 별칭(friendly name)은 `web`\n- 루트 CA 와 다른 키는 넣지 않습니다',
     '인증서 셋은 이름·유효 기간을, 키 셋은 인증서 안의 공개키와 키에서 뽑은 공개키가 같은지로 짝을 찾으세요. 묶음을 만드는 명령은 `openssl pkcs12 -help` 에서 내보내기(export) 옵션을 찾으세요. 다 만든 뒤 같은 명령으로 내용을 읽어 확인하세요.',
     "cd /srv/lab/p12\nfor c in cert-a cert-b cert-c; do\n  if openssl x509 -in $c.crt -noout -checkend 0 >/dev/null && openssl x509 -in $c.crt -noout -subject | grep -q 'CN *= *web.example.internal$'; then CERT=$c.crt; fi\ndone\nfor k in key-1 key-2 key-3; do\n  if [ \"$(openssl pkey -in $k.pem -pubout)\" = \"$(openssl x509 -in $CERT -pubkey -noout)\" ]; then KEY=$k.pem; fi\ndone\necho \"인증서=$CERT 키=$KEY\"\nopenssl pkcs12 -export -inkey $KEY -in $CERT -certfile intermediate.crt -name web -passout pass:labpass -out web.p12\nopenssl pkcs12 -in web.p12 -passin pass:labpass -nokeys | grep -E 'friendlyName|subject'\n\n"
     "# -in 은 서버 인증서, -certfile 은 체인에 같이 넣을 중간 인증서. -name 이 별칭(friendlyName)이다. 키는 인증서의 공개키와 같은 것만 -inkey 로 준다. 루트는 클라이언트가 이미 믿고 있으므로 넣지 않는다",
     P12, [chk('현재 유효한 인증서와 짝 키, 중간 인증서가 별칭 web 으로 들어 있다', P12_CHK)])

# ===== 퀴즈 =====
b.choice('지문을 등록해 둔 파트너가 갱신 뒤 모두 거절한다',
         '결제 파트너가 우리 서버 인증서의 **SHA-256 지문**을 등록해 두고 그것과 같아야만 접속을 허용합니다. 우리는 개인 키는 그대로 두고 인증서만 갱신했는데, 파트너 쪽에서 접속이 모두 거절됩니다. 키가 바뀌지 않는 한 갱신해도 계속 통과하고 **다른 키로 만든 위조 인증서는 걸러 내려면** 파트너가 무엇을 등록해야 할까요?',
         '갱신하면 인증서 파일의 어떤 부분이 바뀌고 어떤 부분은 그대로인지 생각해 보세요.',
         ['인증서 안의 공개키만 뽑아 낸 해시', '인증서 파일 전체를 해시한 지문 값', '인증서를 발급해 준 CA 의 이름 글자', '인증서의 일련번호와 만료 날짜 쌍'], 0,
         '지문은 인증서 파일 전체의 해시라서 갱신하면(일련번호·유효 기간이 바뀌므로) 달라집니다. 같은 키로 갱신해도 안 바뀌는 것은 인증서 안의 공개키이므로 그 해시(SPKI 핀)를 등록하면 갱신 뒤에도 통과합니다. 발급 CA 이름만 보면 같은 CA 가 다른 키로 발급한 인증서도 통과하고, 일련번호와 만료일은 갱신 때마다 바뀝니다.')
b.fill('인증서가 CA 인지 확인', '`ca.pem` 이 **CA 인증서인지 아닌지**(`CA:TRUE` 또는 `CA:FALSE`)가 적힌 확장 한 가지만 출력하려고 합니다. 빈칸을 채우세요.', 'CA 여부(CA:TRUE)와 그 CA 아래로 만들 수 있는 체인 길이 제한(pathlen)을 담는 확장입니다. 키 용도나 이름 목록이 아닙니다.',
       'openssl x509 -in ca.pem -noout -ext {0}', ['basicConstraints', 'keyUsage', 'extendedKeyUsage', 'subjectAltName'], [0],
       'basicConstraints 확장에 CA:TRUE/CA:FALSE 와 pathlen 이 들어 있어 이 인증서가 다른 인증서에 서명할 수 있는 CA 인지 알 수 있습니다. keyUsage 는 서명·암호화 같은 키 사용 방식, extendedKeyUsage 는 serverAuth·clientAuth 같은 용도, subjectAltName 은 유효한 이름 목록입니다.')
b.order('클라이언트 인증서를 새로 발급해 서버에 적용하는 순서',
        '사내 서버가 접속하는 쪽에도 인증서를 요구하도록 바꾸고, 새 클라이언트 한 곳에 인증서를 발급해 연결하려고 합니다. 서명 요청은 클라이언트의 키가 있어야 만들 수 있고, 서버 설정(믿을 CA 지정)은 발급 작업이 모두 끝난 뒤에 합니다. **발급된 인증서에 문제가 없는지 확인한 뒤에만** 서버 설정을 건드리고, 접속 시험은 **서버가 새 설정으로 돌고 있을 때 마지막**에 합니다. 올바른 순서로 놓으세요.',
        '무엇이 무엇을 필요로 하는지(키, 서명 요청, 발급된 인증서, 서버 설정)를 이어 보세요.',
        ['서버가 클라이언트 인증서를 요구하고 그 CA 를 믿도록 설정하고 다시 띄운다', '클라이언트 인증서와 키로 서버에 접속해 거절되지 않는지 확인한다', '클라이언트의 개인 키를 만들고 그 키로 인증서 서명 요청서를 만든다', '발급된 인증서의 만료일·용도(clientAuth)가 맞는지 openssl x509 로 확인한다', 'CA 가 서명 요청서에 서명해 클라이언트 인증서를 발급한다'], [2, 4, 3, 0, 1],
        '클라이언트의 키와 서명 요청서가 먼저이고, 그것을 CA 가 서명해 인증서가 나옵니다. 서버를 바꾸기 전에 만료일과 용도(clientAuth)를 파일 상태에서 확인해 두면 설정을 바꾼 뒤 "인증서 문제인가 서버 설정 문제인가"를 가르기 쉽습니다. 서버가 CA 를 믿도록 설정하고 다시 띄운 뒤에, 마지막으로 실제 접속으로 거절되지 않는지 확인합니다.')

if __name__ == '__main__':
    preview(b)
