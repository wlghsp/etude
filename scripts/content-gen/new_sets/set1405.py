import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1405: 리눅스 단원 53(운영 도구 한 줄씩: 성능·스케줄·sed·awk) 쉬운 실습 5개(퀴즈 없음) — 퀴즈 273(sed 와 awk 심화 2/2) 뒤에 둔다.
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(코디네이터 배정, /tmp/fill/brief.md).
# 비교한 세트(로컬 DB 에서 단원 53 전체와 리눅스 분야 실습의 풀이를 sed·awk 구문으로 조회):
#   177·273(sed 주소·s 플래그·-i, awk 필드·NR·NF·배열·printf), 642:7·8(구간 수정, IP 별 합계), 652:4·5(경로별 평균, sed 세 군데·주석 처리),
#   668(두 파일 합치기·블록 꺼내기·뒤집기·날짜 재배열), 680:7·8(-i.bak, 상태 코드 비율), 690(멱등 편집·줄 잇기·백분위·문단 모드·칸 가리기·키별 파일),
#   709(첫 한 곳·설정 청소·교차표·연속 실패, 709:10 은 '이미 나온 값' 퀴즈), 728(링크 설정·여러 줄 치환·조각 끼우기·시간 창·CSV 합치기),
#   754(key=value 합계·구간 분포·블록 삭제·들여쓰기), 27:8(df 사용률), 718:7·719:6(여러 줄이 한 기록), 797:1(tolower 명단 비교).
#   순서를 지킨 중복 제거(!seen[$0]++)를 손으로 하는 실습, 머리글에서 열 번호를 찾는 스크립트, length 와 FILENAME·FNR 로 여러 파일의 긴 줄 찾기,
#   단위가 붙은 숫자로 그룹별 최댓값 줄 고르기, 검사기가 알려 준 줄 번호만 sed 로 고치기는 어디에도 없다.
# 겹치지 않게 고른 것:
#   1 여러 목록을 합치되 처음 나온 순서를 지키며 중복 제거 — sort -u 는 순서를, uniq 는 떨어진 중복을 놓친다.
#   2 열 순서가 바뀌는 CSV 에서 열 이름으로 합계 내는 스크립트 — amount 와 amount_usd 처럼 이름 일부가 같은 열이 함정.
#   3 여러 파일에서 100자를 넘는 줄의 파일:줄번호 — NR 이 아니라 FNR, 정확히 100자는 빼기.
#   4 서비스별 가장 느린 요청 한 줄 — "980ms" 와 "1200ms" 를 문자열로 비교하면 틀린다(+0).
#   5 검사기가 알려 준 줄 번호의 값만 sed 로 바꾸기 — 같은 줄이 다른 곳에도 있어 전체 치환은 틀린다.
# 샌드박스 linux(etude-linux: ubuntu 22.04, sh=dash, mawk, GNU sed). 데이터는 setup 이 awk(srand 시드)로 매번 새로 만들고,
#   기대값은 /var/tmp/.lab1405_* 에 남긴다(학습자는 root, 위협 모델 안). 데이터는 ASCII 만 써서 length 가 바이트·글자 차이로 흔들리지 않게 한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

SEED = "$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 30000 + 1 ))"

def gen(n, d, prog, extra=''):
    g = f'/var/tmp/.lab1405_gen{n}.awk'
    return (f"umask 022; rm -rf {d} /var/tmp/.lab1405_q{n}*; mkdir -p {d}; " + put(g, prog) + "; "
            f"awk -v seed={SEED} -v D={d} -v E=/var/tmp/.lab1405_q{n} -f {g}; rm -f {g}" + (('; ' + extra) if extra else ''))

b = SetBuilder(1405, 'sed·awk 한 줄씩 손연습: 순서를 지킨 중복 제거, 열 이름으로 합계, 여러 파일의 긴 줄, 서비스별 가장 느린 요청, 알려 준 줄만 고치기',
               '앞 퀴즈에서 본 sed 주소와 awk 배열·필드를 현장 작업에 써 봅니다. 여러 목록을 순서를 지키며 합치고, 열 순서가 바뀌는 CSV 에서 열 이름으로 합계를 내고, '
               '여러 파일에서 너무 긴 줄의 위치를 찾고, 서비스별로 가장 느린 요청을 고르고, 검사기가 알려 준 줄만 sed 로 고칩니다.',
               'linux', '리눅스', 53, 88, '✂️',
               [{"title": "The AWK Manual: 배열과 패턴(mawk(1))", "url": "https://man7.org/linux/man-pages/man1/mawk.1.html"},
                {"title": "GNU sed manual: Addresses", "url": "https://www.gnu.org/software/sed/manual/html_node/Addresses-overview.html"}], 1405)
b.use_case = '허용 목록을 합치거나, 열 순서가 바뀌는 내보내기 파일을 집계하거나, 서비스별 최악 요청을 뽑거나, 검사기가 짚은 줄만 고칠 때 한 줄로 끝낼 수 있어요.'

# ---------------------------------------------------------------- 1 순서를 지킨 중복 제거
D1 = '/srv/lab/q1'
GEN1 = r'''BEGIN {
  srand(seed); n = 12
  for (i = 1; i <= n; i++) { do { ip = "10." (10 + int(rand() * 4)) "." (1 + int(rand() * 250)) "." (1 + int(rand() * 250)) } while (ip in used); used[ip] = 1; U[i] = ip; print ip > E }
  k = 0
  for (i = 1; i <= n; i++) {
    S[++k] = U[i]
    if (i >= 3 && rand() < 0.5) S[++k] = U[1 + int(rand() * (i - 2))]   # 바로 앞이 아닌, 앞에 나온 주소를 한 번 더
  }
  S[++k] = U[1 + int(rand() * n)]; S[++k] = U[1 + int(rand() * n)]
  a = int(k / 3); c = int(k * 2 / 3)
  for (i = 1; i <= k; i++) { f = (i <= a) ? "10-base.list" : (i <= c) ? "20-team.list" : "30-extra.list"; print S[i] > (D "/allow.d/" f) }
}'''
S1 = gen(1, D1, GEN1).replace(f'mkdir -p {D1};', f'mkdir -p {D1}/allow.d; rm -f /tmp/allow.txt;')
b.nt('허용 목록 세 개를 합치되 먼저 나온 순서는 지키기',
     f'방화벽 허용 목록이 `{D1}/allow.d/` 에 파일 세 개(`10-base.list`, `20-team.list`, `30-extra.list`)로 나뉘어 있습니다. '
     '규칙은 위에서부터 차례로 적용되므로 **순서가 중요** 한데, 파일마다 같은 주소가 겹쳐 있습니다.\n\n'
     '세 파일을 이름 순서대로 이어 붙인 뒤, 같은 주소는 **처음 나온 한 번만** 남기고 나머지 순서는 그대로 둔 결과를 `/tmp/allow.txt` 에 쓰세요.',
     '`sort -u` 는 중복을 없애지만 순서를 바꿉니다. `uniq` 는 바로 이웃한 같은 줄만 없앱니다. awk 배열에 "본 줄" 을 기록해 두고, 처음 보는 줄만 출력하는 패턴을 생각해 보세요.',
     f"cat {D1}/allow.d/*.list | wc -l\n"
     f"cat {D1}/allow.d/*.list | awk '!seen[$0]++' > /tmp/allow.txt\n"
     f"cat /tmp/allow.txt\n\n"
     f"# seen[$0]++ 는 그 줄을 본 횟수를 돌려준 뒤 1 늘린다. 처음 보면 0 이라 !0 = 참이 되어 출력되고, 두 번째부터는 거짓이라 빠진다\n"
     f"# awk 는 패턴만 있고 동작이 없으면 그 줄을 출력한다. 정렬하지 않으니 처음 나온 순서가 그대로 남는다",
     S1,
     [chk('주소를 한 번씩만 썼다', '[ -s /tmp/allow.txt ] && [ "$(grep -c . /tmp/allow.txt)" = "$(sort -u /tmp/allow.txt | grep -c .)" ]'),
      chk('처음 나온 순서 그대로 모두 남겼다', 'grep . /tmp/allow.txt | sed "s/[[:space:]]*$//" | cmp -s - /var/tmp/.lab1405_q1')])

# ---------------------------------------------------------------- 2 열 이름으로 합계
D2 = '/srv/lab/q2'
GEN2 = r'''function out(file, hdr, rows, keep,   i, j, h, nh, line, v, sa, sq) {
  nh = split(hdr, h, ","); print hdr > file
  for (i = 1; i <= rows; i++) {
    v["order_id"] = 5000 + int(rand() * 4000); v["date"] = sprintf("2026-12-%02d", 1 + int(rand() * 28))
    v["region"] = (rand() < 0.5) ? "seoul" : "busan"; v["amount"] = 100 + int(rand() * 9900)
    v["amount_usd"] = int(v["amount"] / 1400) + 1; v["qty"] = 1 + int(rand() * 20)
    sa += v["amount"]; sq += v["qty"]; line = ""
    for (j = 1; j <= nh; j++) line = line (j > 1 ? "," : "") v[h[j]]
    print line > file
  }
  if (keep != "") print sa, sq > keep
}
BEGIN {
  srand(seed)
  out(D "/jan.csv", "order_id,date,region,amount,qty,amount_usd", 6 + int(rand() * 6), "")
  out(D "/feb.csv", "date,qty,order_id,amount_usd,region,amount", 6 + int(rand() * 6), "")
  out(E "a.csv", "region,amount_usd,qty,order_id,amount,date", 8 + int(rand() * 8), E "a.exp")
  out(E "b.csv", "amount,date,order_id,qty,region,amount_usd", 8 + int(rand() * 8), E "b.exp")
}'''
S2 = gen(2, D2, GEN2)
b.nt('열 순서가 바뀌는 CSV 에서 열 이름으로 합계 내기',
     f'주문 내보내기 파일(`{D2}/jan.csv`, `{D2}/feb.csv`)은 첫 줄이 쉼표로 나뉜 열 이름이고, 내보낼 때마다 **열 순서가 바뀝니다**. '
     '`$4` 처럼 열 번호를 박아 둔 집계 스크립트가 다음 달에 엉뚱한 열을 더했습니다.\n\n'
     f'`{D2}/colsum.sh` 를 만들어, `sh {D2}/colsum.sh 파일 열이름` 으로 실행하면 **첫 줄에서 그 이름과 정확히 같은 열** 을 찾아 둘째 줄부터 그 열의 합계를 숫자 하나로 출력하게 하세요. '
     '예: `sh colsum.sh jan.csv amount`\n\n'
     '채점은 열 순서가 또 다른 파일로 `amount` 와 `qty` 의 합계를 구해 봅니다. 값에는 쉼표나 따옴표가 들어가지 않습니다.',
     '첫 줄(`NR == 1`)에서 `for (i = 1; i <= NF; i++)` 로 열 이름을 하나씩 보고 찾는 이름과 **같은** 열 번호를 기억한 뒤 `next` 로 넘어가세요. '
     '그 뒤 줄에서는 기억한 번호의 필드를 더합니다. 열 이름은 `-v` 로 awk 에 넘깁니다. `amount` 와 `amount_usd` 처럼 이름 일부가 같은 열이 있으니 정규식 일치(`~`)는 조심하세요.',
     f"head -1 {D2}/jan.csv {D2}/feb.csv\n"
     f"cat > {D2}/colsum.sh <<'EOF'\n"
     f"#!/bin/sh\n"
     f"# 사용: colsum.sh 파일 열이름 -> 그 열의 합계 (첫 줄은 열 이름)\n"
     f"awk -F, -v col=\"$2\" 'NR == 1 {{ for (i = 1; i <= NF; i++) if ($i == col) c = i; next }}\n"
     f"  {{ s += $c }}\n"
     f"  END {{ print s + 0 }}' \"$1\"\n"
     f"EOF\n"
     f"sh {D2}/colsum.sh {D2}/jan.csv amount; sh {D2}/colsum.sh {D2}/feb.csv amount; sh {D2}/colsum.sh {D2}/feb.csv qty\n\n"
     f"# 열 번호를 박지 말고 머리글에서 찾으면 내보내기 순서가 바뀌어도 그대로 돈다. 이름은 == 로 정확히 비교한다\n"
     f"# $i ~ col 처럼 정규식으로 찾으면 amount 가 amount_usd 에도 걸려 뒤에 나온 열로 바뀐다",
     S2,
     [chk('colsum.sh 가 있다', f'[ -s {D2}/colsum.sh ]'),
      chk('다른 순서의 파일에서 amount 합계가 맞다',
          f'[ "$(sh {D2}/colsum.sh /var/tmp/.lab1405_q2a.csv amount 2>/dev/null | tr -d "[:space:]")" = "$(cut -d" " -f1 /var/tmp/.lab1405_q2a.exp)" ] && '
          f'[ "$(sh {D2}/colsum.sh /var/tmp/.lab1405_q2b.csv amount 2>/dev/null | tr -d "[:space:]")" = "$(cut -d" " -f1 /var/tmp/.lab1405_q2b.exp)" ]'),
      chk('다른 순서의 파일에서 qty 합계가 맞다',
          f'[ "$(sh {D2}/colsum.sh /var/tmp/.lab1405_q2a.csv qty 2>/dev/null | tr -d "[:space:]")" = "$(cut -d" " -f2 /var/tmp/.lab1405_q2a.exp)" ] && '
          f'[ "$(sh {D2}/colsum.sh /var/tmp/.lab1405_q2b.csv qty 2>/dev/null | tr -d "[:space:]")" = "$(cut -d" " -f2 /var/tmp/.lab1405_q2b.exp)" ]')])

# ---------------------------------------------------------------- 3 여러 파일의 긴 줄
D3 = '/srv/lab/q3'
GEN3 = r'''function body(len,   s, i) { s = ""; for (i = 0; i < len; i++) s = s substr("abcdefghij klmnopqrst uvwxyz", 1 + int(rand() * 28), 1); return s }
function line(len) { return "echo \"" body(len - 7) "\"" }
BEGIN {
  srand(seed); split("build.sh deploy.sh notify.sh", F, " ")
  for (f = 1; f <= 3; f++) {
    p = D "/src/" F[f]; n = 18 + int(rand() * 20); delete kind
    m = 1 + int(rand() * 3); for (j = 0; j < m; j++) kind[2 + int(rand() * (n - 1))] = "L"
    m = 1 + int(rand() * 2); for (j = 0; j < m; j++) { k = 2 + int(rand() * (n - 1)); if (!(k in kind)) kind[k] = "X" }
    print "#!/bin/sh" > p
    for (i = 2; i <= n; i++) {
      if (kind[i] == "L") { print line(101 + int(rand() * 40)) > p; print p ":" i > E }
      else if (kind[i] == "X") print line(100) > p
      else print line(20 + int(rand() * 75)) > p
    }
  }
}'''
S3 = gen(3, D3, GEN3).replace(f'mkdir -p {D3};', f'mkdir -p {D3}/src; rm -f /tmp/long.txt;') + '; sort -o /var/tmp/.lab1405_q3 /var/tmp/.lab1405_q3'
b.nt('스크립트 세 개에서 100자를 넘는 줄 찾기',
     f'코드 규칙에 "한 줄은 100자 이하" 가 생겼습니다. `{D3}/src/` 의 스크립트 세 개에서 **100자를 넘는 줄** 의 위치를 '
     f'`파일경로:줄번호` 꼴로 한 줄에 하나씩 `/tmp/long.txt` 에 쓰세요. 예: `{D3}/src/deploy.sh:12` (정확히 100자인 줄은 넘지 않았으니 빼고, 순서는 상관없습니다)\n\n'
     '파일 내용은 영문자와 공백뿐입니다.',
     'awk 의 `length` 는 지금 줄의 글자 수입니다. 여러 파일을 한 번에 넘기면 `NR` 은 파일을 넘어가도 계속 늘어나니, 파일마다 새로 세는 줄 번호와 지금 파일 이름을 담은 변수를 찾아보세요.',
     f"awk '{{print FILENAME, NR, FNR, length}}' {D3}/src/*.sh | head -3\n"
     f"awk 'length > 100 {{print FILENAME \":\" FNR}}' {D3}/src/*.sh > /tmp/long.txt\n"
     f"cat /tmp/long.txt\n\n"
     f"# NR 은 모든 입력을 통틀어 센 줄 번호, FNR 은 지금 파일 안의 줄 번호다. 둘째 파일부터는 NR 로 적으면 줄 번호가 틀린다\n"
     f"# length 는 length($0) 의 줄임이다. '넘는다' 는 > 100 이고, >= 100 이면 정확히 100자인 줄까지 걸린다",
     S3,
     [chk('파일:줄번호 꼴로 썼다', '[ -s /tmp/long.txt ] && ! grep -vqE "^[[:space:]]*[^:[:space:]]+\\.sh:[0-9]+[[:space:]]*$" /tmp/long.txt'),
      chk('100자를 넘는 줄의 위치가 모두 맞다',
          '[ "$(sed "s#^[[:space:]]*##; s#.*/##; s/[[:space:]]*$//" /tmp/long.txt | grep . | sort -u)" = "$(sed "s#.*/##" /var/tmp/.lab1405_q3 | sort -u)" ]')])

# ---------------------------------------------------------------- 4 서비스별 가장 느린 요청
D4 = '/srv/lab/q4'
GEN4 = r'''BEGIN {
  srand(seed); split("api auth billing search mailer", P, " "); split("/v1/orders /v1/users /v1/login /v1/pay /v1/items /v1/send", R, " ")
  s0 = 1 + int(rand() * 5); k = 0
  for (j = 0; j < 4; j++) {
    svc = P[(s0 + j - 1) % 5 + 1]; m = 5 + int(rand() * 4); top = 1 + int(rand() * m); do { trap = 1 + int(rand() * m) } while (trap == top)
    # j=0 느린 서비스: 모든 요청이 다른 서비스 최댓값보다 크다(전체 상위 몇 줄만 자르면 이 서비스만 나온다)
    # j=1 빠른 서비스: 최댓값이 세 자리(700~990ms, 네 자리만 거르면 빠진다)
    # j=2,3: 최댓값 1000~1499ms 에 900~999ms 한 줄(문자열로 비교하면 이 줄을 고른다)
    for (i = 1; i <= m; i++) {
      if (j == 0)      v = (i == top) ? 2500 + int(rand() * 500) : 1600 + int(rand() * 800)
      else if (j == 1) v = (i == top) ? 700 + int(rand() * 291) : 200 + int(rand() * 450)
      else             v = (i == top) ? 1000 + int(rand() * 500) : ((i == trap) ? 900 + int(rand() * 100) : 200 + int(rand() * 600))
      k++; S[k] = svc; L[k] = v; T[k] = (i == top)
      U[k] = ((rand() < 0.5) ? "GET " : "POST ") R[1 + int(rand() * 6)]
    }
  }
  for (i = k; i > 1; i--) { j = 1 + int(rand() * i); t = S[i]; S[i] = S[j]; S[j] = t; t = L[i]; L[i] = L[j]; L[j] = t; t = T[i]; T[i] = T[j]; T[j] = t; t = U[i]; U[i] = U[j]; U[j] = t }
  sec = 0
  for (i = 1; i <= k; i++) {
    sec += 1 + int(rand() * 40); ln = sprintf("2026-12-21T10:%02d:%02d svc=%s %dms %s", int(sec / 60), sec % 60, S[i], L[i], U[i])
    print ln > (D "/latency.log"); if (T[i]) print ln > E
  }
}'''
S4 = gen(4, D4, GEN4).replace(f'mkdir -p {D4};', f'mkdir -p {D4}; rm -f /tmp/slowest.txt;') + '; sort -o /var/tmp/.lab1405_q4 /var/tmp/.lab1405_q4'
b.nt('서비스별로 가장 느린 요청 한 줄씩',
     f'`{D4}/latency.log` 에는 요청마다 `시각 svc=서비스 지연ms 메서드 경로` 가 한 줄씩 있습니다. 장애 회고에 붙이려고 **서비스마다 지연이 가장 컸던 요청의 줄** 을 '
     '원래 줄 모양 그대로 하나씩 `/tmp/slowest.txt` 에 쓰세요(서비스 순서는 상관없습니다).',
     '서비스(`$2`)를 키로 하는 배열 두 개에 "지금까지 가장 큰 지연" 과 "그 줄" 을 기억해 두고, END 에서 줄을 출력하세요. '
     '지연 값에는 `ms` 가 붙어 있어 그대로 비교하면 문자열 비교가 됩니다(`"980ms" > "1200ms"`). 숫자로 바꾸는 방법은 `+ 0` 입니다.',
     f"head -3 {D4}/latency.log\n"
     f"awk '{{ v = $3 + 0; if (!($2 in max) || v > max[$2]) {{ max[$2] = v; line[$2] = $0 }} }}\n"
     f"     END {{ for (s in line) print line[s] }}' {D4}/latency.log > /tmp/slowest.txt\n"
     f"cat /tmp/slowest.txt\n\n"
     f"# \"1200ms\" + 0 은 앞의 숫자 부분만 읽어 1200 이 된다. + 0 없이 비교하면 글자 순서로 비교해 '9' 로 시작하는 980ms 가 더 크다고 나온다\n"
     f"# for (s in 배열) 의 순서는 정해져 있지 않다. 순서가 필요하면 출력 뒤에 sort 를 붙인다",
     S4,
     [chk('서비스마다 한 줄씩 썼다', '[ "$(grep -c . /tmp/slowest.txt)" = 4 ] && [ "$(grep -o "svc=[a-z]*" /tmp/slowest.txt | sort -u | wc -l)" = 4 ]'),
      chk('서비스별로 가장 느린 요청 줄이 맞다', '[ "$(grep . /tmp/slowest.txt | sed "s/[[:space:]]*$//" | sort)" = "$(cat /var/tmp/.lab1405_q4)" ]')])

# ---------------------------------------------------------------- 5 알려 준 줄만 고치기
D5 = '/srv/lab/q5'
GEN5 = r'''function emit(s) { ln++; print s > (D "/app.ini"); print s > (E ".exp") }
BEGIN {
  srand(seed); split("search_v2 dark_mode new_cart quick_pay beta_menu old_report rec_feed live_chat img_cdn fast_login multi_addr gift_card", N, " ")
  emit("# 기능 플래그. enabled = true 이면 켜진다"); emit("")
  n = 9 + int(rand() * 4); c = 0; while (c < 3) { i = 1 + int(rand() * n); if (!(i in bad)) { bad[i] = 1; c++ } }
  t = 0; for (i = 1; i <= n; i++) { on[i] = (i in bad) || (rand() < 0.8); if (on[i] && !(i in bad)) t++ }
  while (t < 3) { i = 1 + int(rand() * n); if (!on[i]) { on[i] = 1; t++ } }   # 고칠 곳 밖에도 enabled = true 가 적어도 3개
  for (i = 1; i <= n; i++) {
    emit("[feature." N[i] "]")
    if (rand() < 0.5) emit("owner = team" (1 + int(rand() * 5)))
    if (i in bad) { ln++; print "enabled = true" > (D "/app.ini"); print "enabled = false" > (E ".exp"); printf "app.ini:%d: feature.%s is deprecated, set enabled = false\n", ln, N[i] > (D "/lint.txt") }
    else emit("enabled = " (on[i] ? "true" : "false"))
    emit("rollout = " (10 * (1 + int(rand() * 10))))
    emit("")
  }
}'''
S5 = gen(5, D5, GEN5)
b.nt('검사기가 짚은 줄만 sed 로 고치기',
     f'설정 검사기가 `{D5}/app.ini` 를 보고 `{D5}/lint.txt` 에 `app.ini:줄번호: 설명` 꼴로 고칠 곳을 남겼습니다. '
     '짚은 줄은 모두 `enabled = true` 인데, 같은 줄이 다른 기능 블록에도 여럿 있어서 전부 바꾸면 안 됩니다.\n\n'
     f'`lint.txt` 가 짚은 줄만 `enabled = false` 로 바꾸고, 다른 줄은 한 글자도 바꾸지 말고 `{D5}/app.ini` 를 그 자리에서 고치세요.',
     'sed 명령 앞에 줄 번호를 적으면 그 줄에만 적용됩니다(`12s/a/b/`). `-e` 를 여러 번 주거나, `lint.txt` 에서 줄 번호만 잘라 반복문으로 돌려도 됩니다.',
     f"cat {D5}/lint.txt\n"
     f"grep -n 'enabled = true' {D5}/app.ini\n"
     f"for n in $(cut -d: -f2 {D5}/lint.txt); do sed -i \"${{n}}s/= true/= false/\" {D5}/app.ini; done\n"
     f"for n in $(cut -d: -f2 {D5}/lint.txt); do sed -n \"${{n}}p\" {D5}/app.ini; done\n\n"
     f"# 주소 없는 s 는 모든 줄에 적용된다. 줄 번호 주소를 붙이면 그 줄만 바뀐다. 줄 번호는 편집하다 줄을 넣거나 지우면 밀리니,\n"
     f"# 줄 수를 바꾸지 않는 치환만 이렇게 하고, 줄을 지우거나 넣을 때는 뒤에서부터 고친다",
     S5,
     [chk('짚은 줄이 모두 false 다',
          f'[ -s {D5}/lint.txt ] && for n in $(cut -d: -f2 {D5}/lint.txt); do [ "$(sed -n "${{n}}p" {D5}/app.ini)" = "enabled = false" ] || exit 1; done'),
      chk('다른 줄은 그대로다', f'cmp -s {D5}/app.ini /var/tmp/.lab1405_q5.exp')])

if __name__ == '__main__':
    preview(b)
