import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 795: 단원 52(명령어 한 줄씩 2: 로그·쉘·텍스트)의 짝 실습. 장애 때 운영자가 표준 도구로 로그를 읽고 "결론"을 내는 연습이다. 명령을 채점하지 않고, 실행할 때마다 새로 만들어지는 로그에서
# 학습자가 계산한 값을 체크가 같은 데이터에서 다시 계산해 비교한다(값을 외워 쓸 수 없다).
# 비교한 기존 세트(리눅스 터미널 전체 + 같은 단원 퀴즈 + 형제 파일 641~790):
#  15·30·49·261·266·341(grep ERROR·sort|uniq -c·IP 순위·코드별 개수), 651(두 시각 사이 로그), 662(요청 번호 문맥, 시간대별 오류 수, 회전 gz 를 시간 순으로 grep, 서울 시각 구간), 689(스택 트레이스째 ERROR 기록 뽑기),
#  698(서버별 마지막 상태, 시작·종료 짝, ssh 실패 IP 순위), 718(두 줄 한 기록), 738(ms/s 섞인 응답시간, 유효한 IP, 레벨 인자), 754(key=value 합계, 구간별 분포), 762(시각 표기 제각각인 세 로그의 첫 ERROR),
#  690(p95 숫자 한 열), 709(awk in 배열), 680(상태 코드 비율), 264·181·338(zcat/zgrep 기초).
# 새 점: (1) 분당 에러율(ERROR 줄/전체 줄)이 기준을 넘어 5분 이어지는 첫 분 — 건수가 아니라 비율, 한 분짜리 튀는 값·줄 수 적은 분·INFO 안의 "ERROR" 낱말이 함정이고 번호와 시간이 뒤섞인 평문·gz 네 개를 모두 합쳐야 함(662 는 문자열 grep 순서, 762 는 서비스별 첫 ERROR)
#  (2) 네 서비스 로그(요청 번호 표기·대소문자·JSON 이 제각각)를 번호로 이어 "실패한 요청이 마지막으로 흔적을 남긴 서비스"를 판정 — 재시도 끝에 성공한 요청은 제외, 같은 번호 중복 제거
#  (3) 접속 로그에서 엔드포인트(경로의 숫자·질의 문자열 정규화)별 p95 를 어제와 비교해 가장 악화된 것 — 평균이 가장 크게 오른 곳(극단값 몇 개)이 함정(690 은 한 열 p95, 754 는 분포)
#  (4) 장애 구간 안 영향 사용자 수·오류 줄 수·상위 3명 폭주 몫 — 줄이 아니라 서로 다른 사용자, 비사용자(user=-, monitor) 제외(698 의 "마지막 줄 하나"와 다름)
#  (5) 숫자만 다른 메시지를 같은 오류로 보고 어제 없던 새 오류 하나 찾기 — 폭주하는 옛 오류·증가한 옛 오류·WARN·번호만 다른 오류가 함정
#  (6) 여러 줄 스택 트레이스를 가장 안쪽 Caused by 기준 예외 클래스별로 기록 수 세기 — 중간 원인이 더 많이 보이는 것·WARN 기록이 함정(689 는 ERROR 기록 통째로 뽑기)
#  (7) 로그가 "찍히지 않은" 가장 긴 구간(멈춘 시점) 찾기 — 합쳐서 시각 순으로 놓아야 하고, 작은 공백이 함정
#  퀴즈: 건수 대 비율, awk 첫 등장 줄 거르기(709 는 in), 영향 사용자 집계 순서.
# 샌드박스(etude-linux, Ubuntu 22.04): awk 는 mawk(gawk 없음), perl·zcat 있음. 데이터는 setup 의 perl 이 실행할 때마다 무작위로 만든다(스크립트를 남기지 않는다). 학습자는 root.
# 한계: 데이터 파일 자체를 고쳐 답을 맞추는 것은 막지 못한다(체크가 같은 파일을 다시 읽는다). 값이 무작위라 외워 쓴 답은 통과하지 못한다.

# 학습자가 입력 데이터를 고쳐 답을 맞추지 못하게, 만든 직후 데이터의 해시를 root 전용 파일에 남기고 체크가 먼저 비교한다.
# 해시는 풀어 놓은(zcat -f) 내용 기준이고, 1·7 은 줄 순서를 무시해 gz 를 풀어도 같다.
HS = {1: "zcat -f /srv/lab/t1/app.log* | LC_ALL=C sort", 2: "cat /srv/lab/t2/gateway.log /srv/lab/t2/orders.log /srv/lab/t2/payments.log /srv/lab/t2/ledger.log",
      3: "cat /srv/lab/t3/yesterday.log /srv/lab/t3/today.log", 4: "cat /srv/lab/t4/app.log /srv/lab/t4/incident.txt", 5: "cat /srv/lab/t5/yesterday.log /srv/lab/t5/today.log",
      6: "cat /srv/lab/t6/app.log", 7: "zcat -f /srv/lab/t7/app.log* | LC_ALL=C sort"}
def SETUP(n, ans, code):
    return ("rm -rf /srv/lab/t%d %s; mkdir -p /srv/lab; perl <<'PERL'\n%s\nPERL\n" % (n, ans, code)
            + "mkdir -p /var/lib/lab-cache; ( %s ) | sha256sum | cut -c1-64 > /var/lib/lab-cache/t%d; chmod 600 /var/lib/lab-cache/t%d\n" % (HS[n], n, n))
def HASH(n): return chk('입력 데이터 파일이 처음 상태 그대로이다', '[ "$( %s | sha256sum | cut -c1-64 )" = "$(cat /var/lib/lab-cache/t%d 2>/dev/null)" ]' % (HS[n], n))

G1 = r'''use strict; srand(time ^ ($$ << 8));
sub iso { my @t = gmtime(shift); sprintf("%04d-%02d-%02dT%02d:%02d:%02dZ", $t[5]+1900, $t[4]+1, $t[3], $t[2], $t[1], $t[0]) }
my $dir = "/srv/lab/t1"; mkdir $dir;
my $base = 1795000000 - (1795000000 % 86400) + 3600 * int(rand(20));
my $on = 70 + int(rand(60)); my $len = 8 + int(rand(20));
my $s1 = 10 + int(rand(30)); my $s2 = $on - 20 - int(rand(8)); my $thin = 5 + int(rand(5));
my @errmsg = ("upstream timeout", "db connection refused", "queue full", "tls handshake failed");
my $want = $base / 60 + $on; my ($ok, @L, @b, $N);
for my $try (1 .. 50) {
  @L = ();
  for my $m (0 .. 179) {
    my $n = 30 + int(rand(40)); my $e = int($n * 0.02 + rand(2));
    $e = int(($n - 1) / 10) if $e > int(($n - 1) / 10);
    if ($m == $thin) { $n = 3; $e = 2 }
    elsif ($m >= $s1 && $m < $s1 + 2) { $e = int($n * 0.25 + 0.99) }
    elsif ($m >= $s2 && $m < $s2 + 4) { $e = int($n * 0.3 + 0.99) }
    elsif ($m >= $on && $m < $on + $len) { $e = int($n * 0.15 + 0.99) + int(rand($n * 0.25)) }
    for my $i (1 .. $n) {
      my $ts = $base + $m * 60 + int(rand(60)); my ($lv, $msg);
      if ($i <= $e) { $lv = "ERROR"; $msg = $errmsg[int(rand(@errmsg))] }
      elsif (rand() < 0.07) { $lv = "WARN"; $msg = "retrying after error" }
      elsif (rand() < 0.13) { $lv = "INFO"; $msg = "ERROR budget ok" }
      else { $lv = rand() < 0.5 ? "INFO" : "DEBUG"; $msg = "request handled" }
      push @L, [$ts + rand(90), $ts, sprintf("%s level=%s svc=checkout id=%06x msg=\"%s\"", iso($ts), $lv, int(rand(16777216)), $msg)];
    }
  }
  # 체크와 같은 방식(같은 줄은 한 번만, 분별 전체·ERROR 줄 수, 20줄 이상·10% 이상 5분 연속)으로 답을 다시 계산해 의도한 분과 같을 때만 쓴다
  my (%seen, %t, %e);
  for my $l (@L) { next if $seen{$l->[2]}++; my $k = int($l->[1] / 60); $t{$k}++; $e{$k}++ if $l->[2] =~ / level=ERROR /; }
  my $x; for my $k (sort { $a <=> $b } keys %t) { my $g = 1; for my $i (0 .. 4) { my $q = $k + $i; $g = 0 unless ($t{$q} // 0) >= 20 && ($e{$q} // 0) * 10 >= ($t{$q} // 0) } if ($g) { $x = $k; last } }
  if (defined $x && $x == $want) { $ok = 1; last }
}
die "no valid data" unless $ok;
@L = sort { $a->[0] <=> $b->[0] } @L; $N = @L;
my @idx = grep { int(($L[$_][1] - $base) / 60) == $on } 0 .. $N - 1;
my $b2 = $idx[int(@idx / 2)];
@b = (int($N * (0.1 + rand(0.2))), $b2, int($N * (0.75 + rand(0.2))));
my @nat = ("app.log.3.gz", "app.log.2.gz", "app.log.1", "app.log"); my @nm;
do { @nm = @nat; for (my $i = 3; $i > 0; $i--) { my $j = int(rand($i + 1)); @nm[$i, $j] = @nm[$j, $i] } } while (join(",", @nm) eq join(",", @nat));
my @cut = (0, @b, $N);
for my $c (0 .. 3) {
  my $f = "$dir/$nm[$c]"; my $body = join("", map { $L[$_][2] . "\n" } $cut[$c] .. $cut[$c + 1] - 1);
  if ($f =~ /\.gz$/) { open(G, "| gzip -c > $f") or die; print G $body; close G } else { open(F, ">$f") or die; print F $body; close F }
}'''
G2 = r'''use strict; srand(time ^ ($$ << 8));
sub ymd { my @t = gmtime(shift); sprintf("%04d-%02d-%02d", $t[5]+1900, $t[4]+1, $t[3]) }
sub hms { my @t = gmtime(shift); sprintf("%02d:%02d:%02d", $t[2], $t[1], $t[0]) }
my $dir = "/srv/lab/t2"; mkdir $dir;
my $base = 1795000000 - (1795000000 % 3600) + 3600 * int(rand(40));
my @chain = ("orders", "payments", "ledger");
my $cul = 1 + int(rand(3));            # 1..3 -> index into depth: 1 orders, 2 payments, 3 ledger
my %want; my @dec = grep { $_ ne $cul } (0, 1, 2, 3);
$want{$cul} = 34 + int(rand(15)); $want{$_} = 3 + int(rand(9)) for @dec;
my (%rid, @req); my %used;
sub newrid { my $r; do { $r = sprintf("%08x", int(rand(4294967295))) } while ($used{$r}++); $r }
my $t = $base;
sub add { my ($kind, $depth, $final, $retry) = @_; my $r = newrid(); $t += 1 + int(rand(7)); push @req, { id => $r, t => $t, depth => $depth, final => $final, retry => $retry }; }
add("ok", 3 - int(rand(2)) * 0 - (rand() < 0.35 ? 1 : 0), 200, 0) for 1 .. 300;
add("retok", 2 + int(rand(2)), 200, 1) for 1 .. 26;
for my $d (keys %want) { for (1 .. $want{$d}) { add("fail", $d, (502, 503, 504)[int(rand(3))], rand() < 0.15 ? 1 : 0) } }
@req = sort { $a->{t} <=> $b->{t} } @req;
my (@g, @o, @p, @l);
for my $q (@req) {
  my ($r, $ts, $d) = ($q->{id}, $q->{t}, $q->{depth});
  my $ms = 40 + int(rand(200)); my $fail = $q->{final} >= 500;
  if ($q->{retry}) { my $st = (502, 503)[int(rand(2))]; push @g, [$ts + 2, sprintf("%s %s rid=%s status=%d ms=%d", ymd($ts), hms($ts + 2), $r, $st, 3000)]; $ts += 4; }
  push @g, [$ts + 1, sprintf("%s %s rid=%s status=%d ms=%d", ymd($ts), hms($ts + 1), $r, $q->{final}, $fail ? 3000 : $ms)];
  if ($d >= 1) { push @o, [$ts, sprintf("%s %s.%03d INFO  [req:%s] reserve stock", ymd($ts), hms($ts), int(rand(900)), $r)] }
  if ($d >= 2) { push @p, [$ts, sprintf("{\"ts\":\"%sT%s.%03dZ\",\"request_id\":\"%s\",\"msg\":\"charge begin\"}", ymd($ts), hms($ts), int(rand(900)), $r)] }
  if ($d >= 3) { push @l, [$ts, sprintf("%sT%sZ ledger RID=%s post entry", ymd($ts), hms($ts), uc($r))] }
}
# 정상 요청 일부는 하위 서비스에 호출이 없다(조회만): depth 가 낮은 정상 요청은 위에서 이미 반영
my %f = ("gateway.log" => \@g, "orders.log" => \@o, "payments.log" => \@p, "ledger.log" => \@l);
for my $n (keys %f) { open(F, ">$dir/$n") or die; print F map { $_->[1] . "\n" } sort { $a->[0] <=> $b->[0] } @{$f{$n}}; close F }'''
G3 = r'''use strict; srand(time ^ ($$ << 8));
my $dir = "/srv/lab/t3"; mkdir $dir;
my @ep = (["GET", "/api/orders/#", 180], ["POST", "/api/orders", 260], ["GET", "/api/products", 90], ["GET", "/api/products/#", 70],
          ["GET", "/api/cart", 60], ["POST", "/api/login", 140], ["GET", "/api/search", 220], ["GET", "/healthz", 3]);
my @ix = (0 .. 6); for (my $i = 6; $i > 0; $i--) { my $j = int(rand($i + 1)); @ix[$i, $j] = @ix[$j, $i] }
my ($reg, $dec, $mid) = @ix[0, 1, 2];
my $date = "24/Nov/2026"; my $pdate = "23/Nov/2026";
sub lat { my $b = shift; my $x = $b * (0.6 + rand() * 0.9); $x *= 1 + rand() * rand() * 1.5 if rand() < 0.2; int($x) + 1 }
for my $day (0, 1) {
  my @out;
  for my $e (0 .. 7) {
    my ($m, $p, $b) = @{$ep[$e]}; my $n = 260 + int(rand(160));
    my $nslow = 0; my $out = ($e == $dec && $day) ? 1 + int(rand(3)) : 0;
    for my $k (1 .. $n) {
      my $l = lat($b);
      if ($day) {
        if ($e == $reg && rand() < 0.12) { $l = $b * (7 + int(rand(4))) + int(rand(300)) }
        elsif ($e == $mid) { $l = int($l * 1.18) }
        elsif ($e == $dec && $k <= $out) { $l = 60000 + int(rand(30000)) }
      }
      my $path = $p; $path =~ s/#/1000 + int(rand(90000))/e;
      $path .= "?q=" . join("", map { chr(97 + int(rand(26))) } 1 .. 4) if $p eq "/api/search";
      $path .= "?page=" . (1 + int(rand(5))) if $p eq "/api/products";
      my $ms = (rand() < 0.02) ? "-" : $l;
      my $h = int(rand(24)); my $mi = int(rand(60)); my $se = int(rand(60));
      my $sts = (rand() < 0.03) ? 500 : 200;
      push @out, [$h * 3600 + $mi * 60 + $se, sprintf("203.0.113.%d - u%d [%s:%02d:%02d:%02d +0000] \"%s %s HTTP/1.1\" %d %d time_ms=%s", 1 + int(rand(250)), 100 + int(rand(900)), $day ? $date : $pdate, $h, $mi, $se, $m, $path, $sts, 200 + int(rand(9000)), $ms)];
    }
  }
  open(F, ">$dir/" . ($day ? "today.log" : "yesterday.log")) or die; print F map { $_->[1] . "\n" } sort { $a->[0] <=> $b->[0] } @out; close F;
}'''
G4 = r'''use strict; srand(time ^ ($$ << 8));
my $dir = "/srv/lab/t4"; mkdir $dir;
my $base = 1795000000 - (1795000000 % 86400) + 3600 * int(rand(20));
my $ws = $base + 20 * 60 + int(rand(10)) * 60; my $we = $ws + 30 * 60;    # 점검 구간
my $fs = $ws + 4 * 60 + int(rand(5)) * 60; my $fe = $fs + 14 * 60 + int(rand(6)) * 60;   # 장애 구간
sub hms { my @t = gmtime(shift); sprintf("%04d-%02d-%02d %02d:%02d:%02d", $t[5]+1900, $t[4]+1, $t[3], $t[2], $t[1], $t[0]) }
sub hm { my @t = gmtime(shift); sprintf("%02d:%02d:%02d", $t[2], $t[1], $t[0]) }
my @paths = ("/cart", "/checkout", "/profile", "/orders", "/search");
my (%used, @L);
sub uts { my ($lo, $hi) = @_; my $t; do { $t = $lo + int(rand($hi - $lo)) } while ($used{$t}++); $t }
for my $u (1 .. 140) {
  my $name = sprintf("u%04d", 1000 + int(rand(9000))); $name = sprintf("u%04d", 1000 + int(rand(9000))) while $used{"n$name"}++;
  my $n = 2 + int(rand(10));
  for (1 .. $n) {
    my $t = uts($ws - 600, $we + 600); my $st = 200; my $p = $paths[int(rand(@paths))];
    if ($t >= $fs && $t < $fe) { my $x = rand(); $st = $x < 0.55 ? 503 : $x < 0.65 ? 429 : $x < 0.72 ? 404 : 200 }
    elsif (rand() < 0.02) { $st = 404 }
    push @L, [$t, sprintf("%s user=%s %s %d", hms($t), $name, $p, $st)];
  }
}
for my $k (1 .. 3) { my $name = sprintf("u%04d", 1000 + int(rand(9000))); $name = sprintf("u%04d", 1000 + int(rand(9000))) while $used{"n$name"}++; for (1 .. 30 + int(rand(30))) { my $t = uts($fs, $fe); push @L, [$t, sprintf("%s user=%s /checkout 503", hms($t), $name)] } }
{ my $name = sprintf("u%04d", 1000 + int(rand(9000))); $name = sprintf("u%04d", 1000 + int(rand(9000))) while $used{"n$name"}++; for (1 .. 35 + int(rand(20))) { my $t = uts($we + 30, $we + 600); push @L, [$t, sprintf("%s user=%s /checkout 503", hms($t), $name)] } }
for my $k (1 .. 25) { my $t = uts($ws - 600, $ws - 5); my $nm = sprintf("u%04d", 1000 + int(rand(9000))); push @L, [$t, sprintf("%s user=%s /cart 503", hms($t), $nm)] }
for (1 .. 90) { my $t = uts($ws - 600, $we + 600); my $st = ($t >= $fs && $t < $fe && rand() < 0.6) ? 503 : 200; push @L, [$t, sprintf("%s user=- %s %d", hms($t), $paths[int(rand(@paths))], $st)] }
for (1 .. 60) { my $t = uts($ws - 600, $we + 600); my $st = ($t >= $fs && $t < $fe) ? 503 : 200; push @L, [$t, sprintf("%s user=monitor /healthz %d", hms($t), $st)] }
my @s = map { $_->[1] } sort { ($a->[0] + rand(40)) <=> ($b->[0] + rand(40)) } @L;
open(F, ">$dir/app.log") or die; print F map { "$_\n" } @s; close F;
open(F, ">$dir/incident.txt") or die; printf F "start=%s\nend=%s\n", hm($ws), hm($we); close F;'''
G5 = r'''use strict; srand(time ^ ($$ << 8));
my $dir = "/srv/lab/t5"; mkdir $dir;
my @noisy = ("connection reset by peer 192.0.2.@/# port #", "retry #/5 failed for job #", "upstream 198.51.100.@:8080 timed out after #ms");
my @newpool = ("lock wait exceeded on shard # after #ms", "certificate for host-# expires in # days", "disk quota exceeded for volume # at #%", "replica # lag # seconds behind primary", "worker # killed by out-of-memory handler");
my $new = $newpool[int(rand(@newpool))];
my $gone = "legacy sync job # aborted at step #";
my $rising = "cache refresh failed for shard #";
my $digitonly = "payment declined code #";
sub fill { my $s = shift; $s =~ s/@/1 + int(rand(254))/ge; $s =~ s/#/1 + int(rand(9000))/ge; $s }
sub ts { my ($h, $m, $s) = @_; sprintf("2026-11-24 %02d:%02d:%02d", $h, $m, $s) }
for my $day (0, 1) {
  my @o;
  my $add = sub { my ($lvl, $tpl, $n, $h0, $h1) = @_; for (1 .. $n) { my $sec = $h0 * 3600 + int(rand(($h1 - $h0) * 3600)); push @o, [$sec, sprintf("%s %s [worker-%d] %s", ts(int($sec / 3600), int($sec % 3600 / 60), $sec % 60), $lvl, 1 + int(rand(8)), fill($tpl))] } };
  $add->("ERROR", $noisy[0], 500 + int(rand(300)), 0, 24); $add->("ERROR", $noisy[1], 200 + int(rand(200)), 0, 24); $add->("ERROR", $noisy[2], 150 + int(rand(150)), 0, 24);
  $add->("ERROR", $rising, $day ? 55 + int(rand(30)) : 8 + int(rand(8)), 0, 24);
  $add->("ERROR", $digitonly, 20 + int(rand(20)), 0, 24);
  $add->("ERROR", $gone, 15 + int(rand(10)), 0, 24) unless $day;
  $add->("WARN", "slow query # took #ms", 100, 0, 24); $add->("INFO", "request # handled in #ms", 600, 0, 24);
  if ($day) { my $h0 = 6 + int(rand(14)); $add->("ERROR", $new, 8 + int(rand(20)), $h0, $h0 + 3); $add->("WARN", "queue depth # exceeds soft limit #", 12, 0, 24) }
  @o = sort { $a->[0] <=> $b->[0] } @o;
  open(F, ">$dir/" . ($day ? "today.log" : "yesterday.log")) or die; print F map { $_->[1] . "\n" } @o; close F;
}'''
G6 = r'''use strict; srand(time ^ ($$ << 8));
my $dir = "/srv/lab/t6"; mkdir $dir;
my @roots = ("java.net.SocketTimeoutException: Read timed out", "java.sql.SQLTransientConnectionException: pool exhausted", "java.lang.OutOfMemoryError: Java heap space",
             "org.example.cache.CacheMissStormException: refill queue full", "java.io.IOException: Broken pipe", "org.example.auth.TokenExpiredException: token expired");
my @wrap = ("org.example.order.OrderFailedException: could not place order", "org.example.api.ServiceUnavailableException: backend unavailable", "java.lang.IllegalStateException: request aborted");
my @mid = ("org.example.pool.PoolTimeoutException: no connection in 3000ms", "org.example.http.UpstreamException: call failed");
my @ix = (0 .. 5); for (my $i = 5; $i > 0; $i--) { my $j = int(rand($i + 1)); @ix[$i, $j] = @ix[$j, $i] }
my @cnt; $cnt[$ix[0]] = 30 + int(rand(15)); $cnt[$ix[$_]] = 6 + int(rand(14)) for 1 .. 5;
my @rec;
for my $r (0 .. 5) { for (1 .. $cnt[$r]) { push @rec, { lvl => "ERROR", root => $r } } }
push @rec, { lvl => "WARN", root => int(rand(6)) } for 1 .. 40;
push @rec, { lvl => "ERROR", root => -1 } for 1 .. 12;     # 원인 사슬 없는 단독 예외
push @rec, { lvl => "INFO", root => -2 } for 1 .. 60;
for (my $i = $#rec; $i > 0; $i--) { my $j = int(rand($i + 1)); @rec[$i, $j] = @rec[$j, $i] }
my @frames = ("org.example.web.Handler.handle(Handler.java:#)", "org.example.web.Filter.doFilter(Filter.java:#)", "org.example.core.Dispatcher.run(Dispatcher.java:#)", "java.base/java.lang.Thread.run(Thread.java:#)");
my $t = 1795000000 - (1795000000 % 86400) + 3600; my $out = "";
sub fr { my $n = shift; join("", map { my $f = $frames[int(rand(@frames))]; $f =~ s/#/1 + int(rand(900))/e; "\tat $f\n" } 1 .. $n) }
for my $r (@rec) {
  $t += 1 + int(rand(30)); my @tt = gmtime($t); my $ts = sprintf("%04d-%02d-%02d %02d:%02d:%02d", $tt[5]+1900, $tt[4]+1, $tt[3], $tt[2], $tt[1], $tt[0]);
  if ($r->{lvl} eq "INFO") { my $c = (split /: /, $roots[int(rand(6))])[0]; $out .= "$ts INFO  http - handled request in " . (10 + int(rand(300))) . "ms (last failure was $c)\n"; next }
  $out .= "$ts $r->{lvl} " . ($r->{lvl} eq "ERROR" ? "worker" : "sched") . " - task failed\n";
  my $w = $wrap[int(rand(@wrap))]; $w =~ s/\n//;
  if ($r->{root} == -1) { $out .= (split /: /, $w)[0] . ": " . (split /: /, $w, 2)[1] . "\n" . fr(2 + int(rand(3))); next }
  $out .= "$w\n" . fr(2 + int(rand(3)));
  if (rand() < 0.75) { $out .= "Caused by: " . $mid[int(rand(@mid))] . "\n" . fr(1 + int(rand(3))) . "\t... " . (3 + int(rand(20))) . " more\n" }
  $out .= "Caused by: $roots[$r->{root}]\n" . fr(1 + int(rand(3))) . "\t... " . (3 + int(rand(20))) . " more\n";
}
open(F, ">$dir/app.log") or die; print F $out; close F;'''
G7 = r'''use strict; srand(time ^ ($$ << 8));
my $dir = "/srv/lab/t7"; mkdir $dir;
my $base = 1795000000 - (1795000000 % 86400) + 3600 * int(rand(20)); my $T = 90 * 60;
my $glen = 50 + int(rand(70)); my $gs = 1500 + int(rand(3000));
my @small = map { [600 + int(rand(4200)), 18 + int(rand(14))] } 1 .. 4;
sub iso { my @t = gmtime(shift); sprintf("%04d-%02d-%02d %02d:%02d:%02d", $t[5]+1900, $t[4]+1, $t[3], $t[2], $t[1], $t[0]) }
my @acts = ("poll queue", "flush batch", "refresh token", "sync state", "heartbeat");
my $t = 0; my @L; my $id = 0;
while ($t < $T) {
  my $in = ($t > $gs && $t < $gs + $glen); for my $s (@small) { $in = 1 if $t > $s->[0] && $t < $s->[0] + $s->[1] }
  push @L, [$t + rand(70), $t, sprintf("%s worker-%d %s ok seq=%d", iso($base + $t), 1 + int(rand(4)), $acts[int(rand(@acts))], ++$id)] unless $in;
  $t += 1 + int(rand(3));
}
# 비워 둔 구간 직전·직후 줄이 있도록 gs+glen 이후 첫 줄 보장
@L = sort { $a->[0] <=> $b->[0] } @L; my $N = @L;
my @b = (int($N * (0.2 + rand(0.15))), int($N * (0.55 + rand(0.2))));
my @nm = ("app.log", "app.log.1", "app.log.2.gz"); for (my $i = 2; $i > 0; $i--) { my $j = int(rand($i + 1)); @nm[$i, $j] = @nm[$j, $i] }
my @cut = (0, @b, $N);
for my $c (0 .. 2) { my $f = "$dir/$nm[$c]"; my $body = join("", map { $L[$_][2] . "\n" } $cut[$c] .. $cut[$c + 1] - 1);
  if ($f =~ /\.gz$/) { open(G, "| gzip -c > $f") or die; print G $body; close G } else { open(F, ">$f") or die; print F $body; close F } }'''
C1 = r'''use Time::Local; my (%t,%e,%s);
open(P,"zcat -f /srv/lab/t1/app.log* |") or exit 1;
while(<P>){chomp; next if $s{$_}++; next unless /^(\d+)-(\d+)-(\d+)T(\d+):(\d+):\d+Z level=(\w+)/; my $k=timegm(0,$5,$4,$3,$2-1,$1); $t{$k}++; $e{$k}++ if $6 eq "ERROR"}
my $x; for my $k (sort {$a<=>$b} keys %t){ my $g=1; for my $i (0..4){ my $q=$k+60*$i; $g=0 unless $t{$q}>=20 && $e{$q}*10>=$t{$q} } if($g){ my @z=gmtime($k); $x=sprintf("%02d:%02d",$z[2],$z[1]); last } }
open(A,"/tmp/onset.txt") or exit 1; my @l=grep {/\S/} <A>; exit 1 unless @l==1 && defined $x; $l[0]=~s/^\s+|\s+$//g; exit($l[0] eq $x ? 0 : 1);'''
C2 = r'''my %ord=(gateway=>0,orders=>1,payments=>2,ledger=>3); my @n=qw(gateway orders payments ledger);
open(G,"/srv/lab/t2/gateway.log") or exit 1; my %st; while(<G>){ $st{$1}=$2 if /rid=(\w+) status=(\d+)/ } close G;
my %d; for my $f (@n){ open(F,"/srv/lab/t2/$f.log") or next; while(<F>){ my $id = /rid=(\w+)/i ? $1 : /\[req:(\w+)\]/ ? $1 : /request_id":"(\w+)"/ ? $1 : next; $id=lc $id; $d{$id}=$ord{$f} if !defined $d{$id} || $ord{$f}>$d{$id} } close F }
my %c; for my $id (keys %st){ $c{$d{$id}}++ if $st{$id}>=500 }
my ($b)=sort {$c{$b}<=>$c{$a}} keys %c; exit 1 unless defined $b;
open(A,"/tmp/hop.txt") or exit 1; my @l=grep {/\S/} <A>; exit 1 unless @l==1; exit(($l[0]=~/^\s*(\w+)\s+(\d+)\s*$/ && $1 eq $n[$b] && $2==$c{$b}) ? 0 : 1);'''
C3 = r'''my %v;
for my $d (qw(yesterday today)){ open(F,"/srv/lab/t3/$d.log") or exit 1; while(<F>){ next unless /"(\w+) (\S+) HTTP[^"]*" \d+ \d+ time_ms=(\d+)$/; my ($m,$p,$t)=($1,$2,$3); $p=~s/\?.*//; $p=~s{/\d+(?=/|$)}{/:id}g; push @{$v{"$m $p"}{$d}},$t } close F }
my ($best,$bs,$bt); for my $k (sort keys %v){ my %p; for my $d (qw(yesterday today)){ my @s=sort {$a<=>$b} @{$v{$k}{$d}}; my $i=int((95*@s+99)/100); $p{$d}=$s[$i-1] } my $r=$p{today}/$p{yesterday}; if(!defined $best || $r>$bs){ ($best,$bs,$bt)=($k,$r,$p{today}) } }
open(A,"/tmp/regress.txt") or exit 1; my @l=grep {/\S/} <A>; exit 1 unless @l==1; my $a=$l[0]; $a=~s/^\s+|\s+$//g; $a=~s/\s+/ /g; exit($a eq "$best $bt" ? 0 : 1);'''
C4 = r'''open(I,"/srv/lab/t4/incident.txt") or exit 1; my %w; while(<I>){ $w{$1}=$2 if /^(start|end)=(\S+)/ } close I;
my (%c,$lines); open(F,"/srv/lab/t4/app.log") or exit 1; while(<F>){ next unless /^(\S+) (\S+) user=(\S+) \S+ (\d+)$/; my ($d,$t,$u,$s)=($1,$2,$3,$4); next if $u eq "-" || $u eq "monitor"; next if $t lt $w{start} || $t gt $w{end}; next if $s<500; $c{$u}++; $lines++ } close F;
my @v=sort {$b<=>$a} values %c; my $top=$v[0]+$v[1]+$v[2]; my $x=sprintf("affected=%d errlines=%d top3=%d",scalar(keys %c),$lines,$top);
open(A,"/tmp/affected.txt") or exit 1; my @l=grep {/\S/} <A>; exit 1 unless @l==1; my $a=$l[0]; $a=~s/^\s+|\s+$//g; $a=~s/\s+/ /g; exit($a eq $x ? 0 : 1);'''
C5 = r'''my (%y,%c,%f); for my $d (qw(yesterday today)){ open(F,"/srv/lab/t5/$d.log") or exit 1; while(<F>){ next unless /^\S+ (\S+) ERROR \[[^\]]*\] (.*)$/; my ($tm,$m)=($1,$2); $m=~s/\d+/N/g; if($d eq "yesterday"){ $y{$m}=1 } else { $c{$m}++; $f{$m}=$tm if !defined $f{$m} || $tm lt $f{$m} } } close F }
my @n=grep {!$y{$_}} keys %c; exit 1 unless @n==1;
open(A,"/tmp/new_error.txt") or exit 1; my @l=grep {/\S/} <A>; exit 1 unless @l==1; my $a=$l[0]; $a=~s/^\s+|\s+$//g; $a=~s/\s+/ /g; exit($a eq "$c{$n[0]} $f{$n[0]}" ? 0 : 1);'''
C6 = r'''my (%c,$on,$head,$root);
sub fl { if($on){ my $r = defined $root ? $root : $head; $c{$r}++ if defined $r } $on=0; $head=undef; $root=undef }
open(F,"/srv/lab/t6/app.log") or exit 1; while(<F>){ chomp; if(/^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d (\w+)/){ fl(); $on=($1 eq "ERROR"); next } next unless $on; if(/^Caused by: ([\w.\$]+)/){ $root=$1 } elsif(/^([\w.\$]+)(: .*)?$/ && !defined $head){ $head=$1 } } fl();
my ($b)=sort {$c{$b}<=>$c{$a}} keys %c; exit 1 unless defined $b;
open(A,"/tmp/root.txt") or exit 1; my @l=grep {/\S/} <A>; exit 1 unless @l==1; exit(($l[0]=~/^\s*(\S+)\s+(\d+)\s*$/ && $1 eq $b && $2==$c{$b}) ? 0 : 1);'''
C7 = r'''use Time::Local; my (%s,@t);
open(P,"zcat -f /srv/lab/t7/app.log* |") or exit 1; while(<P>){ chomp; next if $s{$_}++; next unless /^(\d+)-(\d+)-(\d+) (\d+):(\d+):(\d+) /; push @t,timegm($6,$5,$4,$3,$2-1,$1) } close P;
@t=sort {$a<=>$b} @t; exit 1 unless @t>10; my ($bs,$bl)=(0,-1); for my $i (1..$#t){ my $d=$t[$i]-$t[$i-1]; if($d>$bl){ ($bs,$bl)=($t[$i-1],$d) } } my @z=gmtime($bs); my $x=sprintf("%02d:%02d:%02d %d",$z[2],$z[1],$z[0],$bl);
open(A,"/tmp/gap.txt") or exit 1; my @l=grep {/\S/} <A>; exit 1 unless @l==1; my $a=$l[0]; $a=~s/^\s+|\s+$//g; $a=~s/\s+/ /g; exit($a eq $x ? 0 : 1);'''

def ONE(path): return chk('답 파일에 내용이 있는 줄이 정확히 한 줄이다', '[ "$(grep -c . %s 2>/dev/null)" = 1 ]' % path)
def VAL(code): return chk('같은 데이터에서 다시 계산한 값과 일치한다', "perl -e '" + code + "'")

b = SetBuilder(795, '장애 로그 읽고 결론 내기: 에러율이 오른 분, 요청이 멈춘 서비스, 엔드포인트별 p95, 영향 사용자 수, 새 오류, 예외 근본 원인, 로그가 끊긴 시간',
               '장애가 났을 때 운영자는 로그 한 줄이 아니라 "언제부터, 어디서, 누구에게, 무엇이 새로운가"를 판단해야 합니다. 번호와 시간이 뒤섞인 회전 로그에서 에러율이 오른 분을 찾고, 서비스 네 곳의 로그를 요청 번호로 이어 실패가 멈춘 곳을 찾고, 엔드포인트별 p95 로 느려진 곳을 가리고, 줄이 아니라 사용자 수로 영향을 세고, 어제 없던 새 오류와 여러 줄 스택 트레이스의 근본 원인을 가려내고, 로그가 한동안 찍히지 않은 구간까지 찾습니다. 실행할 때마다 데이터가 새로 만들어지므로 값을 외워 쓸 수 없고, 직접 계산해야 합니다.',
               'linux', '리눅스', 52, 90, '🔎',
               [{"title": "GNU awk User's Guide", "url": "https://www.gnu.org/software/gawk/manual/gawk.html"},
                {"title": "sort(1)", "url": "https://man7.org/linux/man-pages/man1/sort.1.html"},
                {"title": "gzip / zcat", "url": "https://www.gnu.org/software/gzip/manual/gzip.html"},
                {"title": "uniq(1)", "url": "https://man7.org/linux/man-pages/man1/uniq.1.html"}], 795)

# 1
b.nt('에러가 많아진 것 같은데 정확히 몇 시부터인지 모르겠다: 번호가 뒤섞인 로그 네 개',
     '`/srv/lab/t1` 에 같은 서비스의 로그 `app.log`, `app.log.1`, `app.log.2.gz`, `app.log.3.gz` 가 있습니다. 서버를 옮기며 복사하느라 **파일 번호가 시간 순서와 맞지 않고**, 파일 안에서도 줄이 몇십 초씩 어긋나 있습니다(시각은 모두 UTC). 줄에는 `level=` 로 등급이 적혀 있습니다.\n\n**분(分)별 에러율** = 그 분의 `level=ERROR` 줄 수 ÷ 그 분의 전체 줄 수. 줄이 **20개 미만인 분**은 판단하지 않습니다(조건을 못 채운 것으로 봅니다). 에러율이 **10% 이상**인 분이 **5분 연속**으로 이어진 구간의 **첫 분**을 장애 시작으로 봅니다. 그 분을 `HH:MM` 모양으로 `/tmp/onset.txt` 에 한 줄로 저장하세요.\n\n데이터 파일은 고치지 말고 읽기만 하세요(필요하면 복사본으로 작업).',
     '파일 번호를 믿지 말고 모든 파일을 한꺼번에 읽어 분 단위로 묶으세요. 에러율은 비율이라 분마다 전체 줄 수와 ERROR 줄 수 두 값이 필요합니다. 분 단위 표를 만든 뒤 연속 구간은 표를 따라 내려가며 세면 됩니다.',
     "cd /srv/lab/t1\nzcat -f app.log* | awk '{ m = substr($1, 12, 5); n[m]++; if ($2 == \"level=ERROR\") e[m]++ } END { for (m in n) print m, n[m], e[m] + 0 }' | sort > /tmp/rate.txt\nawk '$2 >= 20 && $3 * 10 >= $2 { if (!run) st = $1; run++; if (run == 5) { print st; exit } ; next } { run = 0 }' /tmp/rate.txt > /tmp/onset.txt\ncat /tmp/onset.txt\n\n# zcat -f 는 평문과 gz 를 가리지 않고 읽는다. 분 키(HH:MM)는 시각 칸의 12~16번째 글자. 분마다 (전체, ERROR) 를 세고 정렬해 연속 5분 조건을 확인한다. 한 분짜리 튀는 값·줄 수가 적은 분은 5분 연속 조건에서 걸러진다",
     SETUP(1, '/tmp/onset.txt /tmp/rate.txt', G1),
     [HASH(1), ONE('/tmp/onset.txt'), VAL(C1)])
# 2
b.nt('결제 요청이 5xx 로 끝난다: 서비스 네 곳의 로그에서 요청이 마지막으로 보인 곳',
     '`/srv/lab/t2` 에 게이트웨이(`gateway.log`)와 그 뒤 서비스 `orders.log` → `payments.log` → `ledger.log` 의 로그가 있습니다. 요청 하나는 게이트웨이에서 시작해 이 순서로 깊이 들어갑니다. 각 서비스는 자기가 받은 요청의 **요청 번호**를 서로 다른 모양으로 적고(대소문자도 다름), 게이트웨이는 요청마다 `status=` 를 남기며 실패하면 **같은 번호로 재시도**해서 줄이 더 생기기도 합니다.\n\n**마지막 상태가 5xx** 인 요청(재시도 끝에 성공한 것은 제외, 같은 번호는 한 건)을 실패 요청이라 합니다. 실패 요청마다 **흔적을 남긴 가장 깊은 서비스**(게이트웨이도 서비스로 셉니다)를 찾고, 실패 요청이 **가장 많이 멈춘 서비스**를 `서비스이름 건수` 모양으로 `/tmp/hop.txt` 에 한 줄 저장하세요. 서비스 이름은 파일 이름에서 `.log` 를 뺀 것입니다.\n\n데이터 파일은 고치지 말고 읽기만 하세요(필요하면 복사본으로 작업).',
     '서비스마다 번호가 적힌 모양이 달라도 번호 자체는 같은 길이의 16진 글자입니다. 먼저 실패 요청 번호 목록을 만들고, 서비스마다 보인 번호 목록과 맞춰 깊이를 정하세요. 재시도 줄이 있어서 줄 수와 요청 수는 다릅니다.',
     "cd /srv/lab/t2\nawk '{ split($3, a, \"=\"); split($4, b, \"=\"); st[a[2]] = b[2] } END { for (i in st) if (st[i] >= 500) print i }' gateway.log | sort > /tmp/failed.ids\nn=0\nfor s in gateway orders payments ledger; do\n  grep -oiE '[0-9a-f]{8}' $s.log | tr 'A-F' 'a-f' | sort -u | sed \"s/\\$/ $n$s/\"\n  n=$((n+1))\ndone | sort -k1,1 -k2,2 | awk '{ d[$1] = $2 } END { for (i in d) print i, d[i] }' | sort | join /tmp/failed.ids - | awk '{ c[$2]++ } END { for (k in c) print k, c[k] }' | sort -k2,2nr | head -n 1 | sed 's/^[0-9]//' > /tmp/hop.txt\ncat /tmp/hop.txt\n\n# 게이트웨이 로그는 시간 순이라 같은 번호의 마지막 줄이 최종 상태(awk 배열이 덮어쓴다). 번호를 소문자로 맞춰 서비스마다 뽑고, 깊이 번호를 붙여 정렬하면 번호별 마지막(가장 깊은) 줄이 남는다. grep 5xx 로 세면 재시도 후 성공한 요청까지 센다",
     SETUP(2, '/tmp/hop.txt /tmp/failed.ids', G2),
     [HASH(2), ONE('/tmp/hop.txt'), VAL(C2)])
# 3
b.nt('오늘부터 일부 요청이 느리다는 제보: 평균이 아니라 p95 로 본 가장 악화된 엔드포인트',
     '`/srv/lab/t3` 의 `yesterday.log` 와 `today.log` 는 같은 서비스의 접속 로그입니다(`IP - 사용자 [시각] "메서드 경로 HTTP/1.1" 상태 바이트 time_ms=응답시간`). 엔드포인트는 **메서드 + 경로**로 구분하되, 경로의 `?` 뒤 질의 문자열은 버리고 경로 중간의 숫자 조각(`/api/orders/88123` 같은 것)은 `:id` 로 바꿔 같은 것으로 묶습니다. `time_ms=-` 인 줄은 제외합니다.\n\n엔드포인트·날짜별 **p95**(작은 값부터 세어 `ceil(0.95 × 개수)` 번째 값, 단위 ms)를 구하고, **오늘 p95 ÷ 어제 p95 가 가장 큰 엔드포인트**를 `메서드 경로 오늘p95` 모양으로 `/tmp/regress.txt` 에 한 줄 저장하세요. (예: `GET /api/foo 300` 처럼 칸은 공백 하나)\n\n데이터 파일은 고치지 말고 읽기만 하세요(필요하면 복사본으로 작업).',
     '평균은 몇 개의 극단값에도 크게 움직입니다. 날짜·엔드포인트마다 응답시간을 숫자 순서로 정렬해 몇 번째 값인지 세는 방식으로 접근하세요. 경로를 같은 모양으로 맞추는 작업이 먼저입니다.',
     "cd /srv/lab/t3\nfor d in yesterday today; do\n  awk '{ m = $6; gsub(/\"/, \"\", m); p = $7; sub(/\\?.*/, \"\", p); gsub(/\\/[0-9]+/, \"/:id\", p); t = $11; sub(/time_ms=/, \"\", t); if (t != \"-\") print m, p, t }' $d.log | sort -k1,1 -k2,2 -k3,3n | awk '{ k = $1 \" \" $2; v[k, ++n[k]] = $3 } END { for (k in n) { r = int((95 * n[k] + 99) / 100); print k, v[k, r] } }' | sort > /tmp/p95_$d.txt\ndone\nawk 'NR == FNR { y[$1 \" \" $2] = $3; next } { r = $3 / y[$1 \" \" $2]; if (r > b) { b = r; best = $0 } } END { print best }' /tmp/p95_yesterday.txt /tmp/p95_today.txt > /tmp/regress.txt\ncat /tmp/regress.txt\n\n# 경로 정규화(질의 제거, 숫자 조각 → :id) 후 날짜별 정렬 순위로 p95 를 뽑는다. 순위 = ceil(0.95n) = int((95n+99)/100). 평균이 가장 오른 곳은 극단값 몇 개가 만든 것일 수 있어 p95 비율과 다르다",
     SETUP(3, '/tmp/regress.txt /tmp/p95_yesterday.txt /tmp/p95_today.txt', G3),
     [HASH(3), ONE('/tmp/regress.txt'), VAL(C3)])
# 4
b.nt('장애 구간에 영향을 받은 사용자가 몇 명인가: 줄 수가 아니라 사람 수',
     '`/srv/lab/t4/app.log` 는 서비스 로그(`날짜 시각 user=사용자 경로 상태`)이고, `/srv/lab/t4/incident.txt` 에 점검할 구간(`start=`, `end=`, 같은 날 UTC, 양 끝 포함)이 적혀 있습니다. 구간 안에서 **`user=-`(로그인 전)와 `user=monitor`(점검용)는 사용자로 세지 않습니다.** 상태 코드가 **500 이상**이면 서비스 오류이고 404·429 같은 4xx 는 오류가 아닙니다.\n\n구간 안에서 (1) 오류를 받은 **서로 다른 사용자 수**, (2) 그 오류 **줄 수**, (3) 오류 줄을 가장 많이 받은 **상위 3명의 오류 줄 수 합**을 `affected=N errlines=L top3=K` 모양으로 `/tmp/affected.txt` 에 한 줄 저장하세요.\n\n데이터 파일은 고치지 말고 읽기만 하세요(필요하면 복사본으로 작업).',
     '구간과 사용자 조건은 시각·사용자 칸을 한 번에 걸러 낼 수 있습니다. 오류 줄에서 사용자 칸만 뽑아 사용자별로 몇 줄인지 세어 큰 순서로 놓으면 세 값이 모두 나옵니다.',
     "cd /srv/lab/t4\nS=$(sed -n 's/^start=//p' incident.txt); E=$(sed -n 's/^end=//p' incident.txt)\nawk -v s=\"$S\" -v e=\"$E\" '$2 >= s && $2 <= e && $3 != \"user=-\" && $3 != \"user=monitor\" && $5 >= 500 { print $3 }' app.log | sort | uniq -c | sort -rn > /tmp/err_by_user.txt\nawk '{ n++; l += $1; if (NR <= 3) t += $1 } END { printf \"affected=%d errlines=%d top3=%d\\n\", n, l, t }' /tmp/err_by_user.txt > /tmp/affected.txt\ncat /tmp/affected.txt\n\n# 오류 줄에서 사용자만 뽑아 sort | uniq -c 로 사용자별 줄 수를 만들면 행 수가 사용자 수, 합이 줄 수다. 재시도를 퍼붓는 몇 명이 줄 수를 크게 부풀리므로 줄 수만 보면 영향 사용자를 과대평가한다",
     SETUP(4, '/tmp/affected.txt /tmp/err_by_user.txt', G4),
     [HASH(4), ONE('/tmp/affected.txt'), VAL(C4)])
# 5
b.nt('오늘 새로 생긴 오류가 있다는데 매번 숫자가 달라 눈으로는 못 찾겠다',
     '`/srv/lab/t5` 의 `yesterday.log` 와 `today.log` 는 같은 서비스의 어제·오늘 로그입니다(`날짜 시각 레벨 [worker-N] 메시지`). 메시지에는 번호·주소·시간처럼 줄마다 다른 숫자가 섞여 있어, **숫자만 다른 메시지는 같은 오류**로 봅니다. 레벨이 **ERROR** 인 줄만 보고(WARN 은 제외), **오늘 처음 나타났고 어제는 한 번도 없던 오류**는 정확히 하나입니다. 오늘 늘어난 옛 오류는 해당하지 않습니다.\n\n그 오류가 오늘 **몇 줄** 있는지와 **처음 찍힌 시각**을 `줄수 HH:MM:SS` 모양으로 `/tmp/new_error.txt` 에 한 줄 저장하세요.\n\n데이터 파일은 고치지 말고 읽기만 하세요(필요하면 복사본으로 작업).',
     '메시지에서 숫자를 같은 글자로 바꾸면 같은 오류가 같은 문장이 됩니다. 어제의 문장 목록을 만들어 두고, 오늘 줄의 문장이 그 목록에 없는 것만 세세요.',
     "cd /srv/lab/t5\nawk '$3 == \"ERROR\" { m = $0; sub(/^[^]]*\\] /, \"\", m); gsub(/[0-9]+/, \"N\", m); print m }' yesterday.log | sort -u > /tmp/y.sig\nawk 'NR == FNR { y[$0] = 1; next } $3 == \"ERROR\" { m = $0; sub(/^[^]]*\\] /, \"\", m); gsub(/[0-9]+/, \"N\", m); if (!(m in y)) { c++; if (c == 1) f = $2 } } END { print c, f }' /tmp/y.sig today.log > /tmp/new_error.txt\ncat /tmp/new_error.txt\n\n# 숫자를 N 으로 바꾼 문장(서명)을 만들어 어제 목록과 비교한다. 로그가 시간 순이라 처음 걸린 줄의 시각이 첫 시각. 많이 찍히는 옛 오류나 번호만 다른 오류는 서명이 어제와 같아 걸러진다",
     SETUP(5, '/tmp/new_error.txt /tmp/y.sig', G5),
     [HASH(5), ONE('/tmp/new_error.txt'), VAL(C5)])
# 6
b.nt('스택 트레이스가 수백 줄: 가장 안쪽 원인 예외별로 몇 건인가',
     '`/srv/lab/t6/app.log` 는 Java 앱 로그입니다. 날짜로 시작하는 줄이 기록의 첫 줄이고, 예외가 있으면 그 아래에 **예외 이름 줄**, 탭으로 들여 쓴 `at ...` 줄, `Caused by: ...` 줄들이 이어집니다. 기록의 **근본 원인**은 **맨 마지막 `Caused by:`** 의 예외이고, `Caused by:` 가 없으면 맨 위 예외 줄의 예외입니다.\n\n**레벨이 ERROR 인 기록**만 대상으로(WARN·INFO 제외) 근본 원인 예외 **클래스**(`패키지.클래스` 전체 이름, 콜론 앞까지)별로 **기록 수**(줄 수가 아닙니다)를 세어, 가장 많은 것 하나를 `클래스 건수` 모양으로 `/tmp/root.txt` 에 한 줄 저장하세요.\n\n데이터 파일은 고치지 말고 읽기만 하세요(필요하면 복사본으로 작업).',
     '한 기록이 몇 줄인지 일정하지 않으니 날짜로 시작하는 줄을 만날 때마다 이전 기록을 마무리하는 식으로 읽어야 합니다. 기록 안에서 값을 계속 덮어쓰면 마지막 값이 남습니다.',
     "cd /srv/lab/t6\nawk 'function flush(  r) { r = (root != \"\") ? root : head; if (on && r != \"\") c[r]++; on = 0; root = \"\"; head = \"\" }\n/^[0-9][0-9][0-9][0-9]-/ { flush(); on = ($3 == \"ERROR\"); next }\non && /^Caused by: / { root = $3; sub(/:$/, \"\", root); next }\non && /^[A-Za-z]/ && head == \"\" { head = $1; sub(/:$/, \"\", head) }\nEND { flush(); for (k in c) print k, c[k] }' app.log | sort -k2,2nr | head -n 1 > /tmp/root.txt\ncat /tmp/root.txt\n\n# 날짜 줄이 새 기록의 시작. ERROR 기록 안에서 Caused by 줄을 만날 때마다 root 를 덮어써 마지막 것만 남기고, 없으면 첫 예외 줄(head)을 쓴다. grep Caused 로 세면 중간 원인까지 세고 WARN 기록도 섞인다",
     SETUP(6, '/tmp/root.txt', G6),
     [HASH(6), ONE('/tmp/root.txt'), VAL(C6)])
# 7
b.nt('서비스가 멈췄던 시간을 로그에서 찾는다: 가장 오래 아무 줄도 없던 곳',
     '`/srv/lab/t7` 에 `app.log`, `app.log.1`, `app.log.2.gz` 가 있습니다(시각은 UTC, 파일 번호는 시간 순서가 아니고 파일 안의 줄도 몇십 초 어긋나 있습니다). 이 워커는 평소 1~3초마다 한 줄을 남기는데, 그날 어느 시점에 한동안 **아무 줄도 남기지 않고 멈춰** 있었던 것 같습니다.\n\n모든 파일을 합쳐 시각 순으로 놓았을 때 **이웃한 두 줄의 시각 차이가 가장 큰 곳**을 찾아, 그 **앞쪽 줄의 시각**과 **차이(초)** 를 `HH:MM:SS 초` 모양으로 `/tmp/gap.txt` 에 한 줄 저장하세요.\n\n데이터 파일은 고치지 말고 읽기만 하세요(필요하면 복사본으로 작업).',
     '이상 징후는 "있는 줄"이 아니라 "없는 줄"입니다. 모든 파일의 시각을 한 줄에 하나씩 초 단위 숫자로 바꿔 정렬하면, 앞 줄과의 차이를 계산해 가장 큰 것을 기억하며 내려갈 수 있습니다.',
     "cd /srv/lab/t7\nzcat -f app.log* | awk '{ split($2, t, \":\"); print t[1] * 3600 + t[2] * 60 + t[3], $2 }' | sort -n | awk 'NR > 1 && $1 - p > g { g = $1 - p; s = ps } { p = $1; ps = $2 } END { print s, g }' > /tmp/gap.txt\ncat /tmp/gap.txt\n\n# 시각을 초로 바꿔 정렬하면 파일 순서·줄 어긋남과 무관하다. 앞 줄과의 차이가 지금까지의 최대보다 크면 그때의 앞 줄 시각을 기억한다. 짧게 끊긴 구간이 여럿 있어 눈으로는 가장 긴 곳을 놓치기 쉽다",
     SETUP(7, '/tmp/gap.txt', G7),
     [HASH(7), ONE('/tmp/gap.txt'), VAL(C7)])
# 8
b.choice('에러 줄이 두 배가 됐다는 알림', '어제 에러 줄이 4,000건이었는데 오늘은 8,000건이라는 알림이 왔습니다. 같은 기간 전체 줄 수는 어제 20만, 오늘 40만입니다. 가장 알맞은 판단은?', '건수만으로는 서비스가 나빠졌는지 알 수 없습니다. 무엇과 비교해야 하는지 생각해 보세요.',
         ['에러율은 2% 로 같아 악화로 단정 못 한다. 줄이 두 배가 된 이유부터 본다', '에러 건수가 두 배이니 품질이 두 배 나빠진 것이다. 직전 배포를 바로 되돌려야 한다', '알림 기준 건수를 두 배로 올려 같은 일이 와도 조용히 지나가도록 설정을 바꾼다', '전체 줄 수는 장애와 무관하니 에러 줄 수만 어제와 비교해 보면 충분하다고 본다'], 0,
         '전체 줄 수가 함께 늘면 건수도 따라 늘기 때문에 비율(에러 줄 ÷ 전체 줄)로 비교해야 합니다. 여기서는 율이 2% 로 같아 건수만으로 서비스가 나빠졌다고 할 수 없고, 트래픽이 늘어서인지 수집이 중복돼서인지 같은 줄 수 증가의 원인과 어제 없던 새 오류 종류가 있는지를 먼저 봅니다. 반대로 건수가 같아도 전체 줄이 줄었다면 율은 오른 것입니다.')
# 9
b.fill('처음 나온 줄만 남기기', '`req.log` 에서 첫 칸의 요청 번호가 같은 줄이 여러 번 나옵니다. 번호마다 **처음 나온 줄만** 남기려고 합니다. 빈칸을 채우세요.', '조건식은 값이 0 이면 거짓이고 배열 칸은 처음 읽으면 0 입니다. 읽은 직후에 그 칸의 값을 바꾸는 방법을 떠올려 보세요.',
       "awk '!seen[$1]{0}' req.log", ['++', '+1', '=1', '*2', '=0'], [0],
       '`seen[$1]++` 는 현재 값(처음엔 0)을 돌려준 뒤 1 을 더합니다. 처음 나온 번호는 `!0` 이 참이라 줄이 출력되고, 이미 본 번호는 `!1` 이 거짓이라 건너뜁니다. `+1` 이나 `*2` 는 칸의 값을 바꾸지 못해 모든 줄이 출력되고, 이 샌드박스의 mawk 에서는 `=1` 과 `=0` 이 `!seen[$1]=1` 처럼 값을 대입할 수 없는 식이라 문법 오류입니다.')
# 10
b.order('장애 구간의 오류 폭주 사용자 상위 3명을 구하는 순서', '장애 구간 로그에서 사용자별 오류 줄 수를 세어 상위 3명의 합을 구합니다. 사용자가 아닌 줄(`user=-`, `monitor`)과 구간 밖 줄은 오류 여부를 보기 전에 **가장 먼저** 버립니다. 순서대로 놓으세요.', '줄을 줄이는 일, 값을 뽑아 세는 일, 세어 놓은 것을 고르는 일 중 무엇이 무엇의 입력인지 생각해 보세요.',
        ['사용자 칸만 뽑아 정렬하고 uniq -c 로 사용자별 오류 줄 수를 센다', '구간 밖 줄과 사용자가 아닌 줄을 걷어 낸다', '줄 수가 큰 순서로 정렬해 위 세 명의 값을 더한다', '상태 코드가 500 이상인 줄만 남긴다'], [1, 3, 0, 2],
        '구간·사용자 조건으로 먼저 줄을 줄인 뒤 오류 줄만 남기고, 사용자 칸을 뽑아 sort | uniq -c 로 사용자별 줄 수를 만들고, 마지막에 큰 순서로 놓아 위 세 명을 더합니다. uniq -c 는 이웃한 줄만 합치므로 사용자 칸을 먼저 정렬해야 하고, 개수가 나오기 전에는 상위를 고를 수 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: '''cd /srv/lab/t4

# 구간을 읽고, 로그의 모양을 본다
cat incident.txt
head -n 3 app.log

''' + EX + '''# 구간 안(시각은 글자 그대로 견줘도 된다)의 5xx 줄에서 사용자만 뽑아, 사람별로 몇 줄인지 센다
awk '$2 >= "06:21:00" && $2 <= "06:51:00" && $5 >= 500 {print $3}' app.log | grep -v -x -e user=- -e user=monitor | sort | uniq -c | sort -rn > /tmp/users.txt
head -n 3 /tmp/users.txt

# 줄 수가 사람 수, 첫 칸의 합이 오류 줄 수, 위 세 줄의 합이 top3 다
wc -l < /tmp/users.txt
awk '{n += $1} END {print n}' /tmp/users.txt
head -n 3 /tmp/users.txt | awk '{n += $1} END {print n}'

# 읽은 세 값을 적는다
echo 'affected=98 errlines=297 top3=137' > /tmp/affected.txt

# 재시도를 퍼붓는 몇 명이 줄 수를 크게 부풀린다. 피해 규모는 줄 수가 아니라 사람 수로 말한다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/onset.sh', runs=['bash /srv/lab/onset.sh', 'cat /tmp/onset.txt'], run=True, code=r'''
#!/bin/bash
# 1) 모든 파일을 한꺼번에 읽어 "분 전체줄수 ERROR줄수" 표를 만든다 (zcat -f 는 압축 안 된 파일도 읽는다)
zcat -f /srv/lab/t1/app.log* | awk '
{
  min = substr($1, 12, 5)          # 2026-11-19T18:00:04Z 에서 18:00 만
  #[ 이 분의 전체 줄 수 all[min] 을 하나 늘리고, 둘째 칸이 level=ERROR 면 err[min] 도 늘린다
  #> 에러율을 구하려면 분마다 두 수가 필요하다
  all[min]++
  if ($2 == "level=ERROR") err[min]++
  #]
}
END { for (m in all) print m, all[m], err[m] + 0 }' | sort > /tmp/rate.txt

# 2) 표를 위에서부터 내려가며 조건에 맞는 분이 다섯 번 이어지는 곳을 찾는다
awk '
#[ 전체($2)가 20 이상이고 ERROR($3)가 전체의 10% 이상인 줄만 아래 { } 로 들어가게 조건을 적는다
#> 나누는 대신 $3 * 10 >= $2 로 견주면 간단하다
#| 0 {
$2 >= 20 && $3 * 10 >= $2 {
#]
  if (run == 0) first = $1         # 이어지기 시작한 분
  run++
  if (run == 5) { print first; exit }
  next
}
{ run = 0 }                        # 끊기면 처음부터 다시 센다
' /tmp/rate.txt > /tmp/onset.txt
'''),
    2: dict(file='/srv/lab/hop.sh', runs=['bash /srv/lab/hop.sh', 'cat /tmp/hops.txt', 'cat /tmp/hop.txt'], end='깊은 서비스부터 보면 처음 발견된 곳이 그 요청이 마지막으로 닿은 곳이다. 줄 수가 아니라 번호로 세야 재시도가 두 번 세어지지 않는다', run=True, code=r'''
#!/bin/bash
cd /srv/lab/t2
# 1) 번호마다 마지막 상태를 남겨, 5xx 로 끝난 요청 번호만 모은다
awk '
{ sub(/^rid=/, "", $3); sub(/^status=/, "", $4) }
#[ 번호($3)별 상태를 배열 last 에 적는다. 같은 번호가 또 나오면 덮어쓰게 둔다
#> 게이트웨이 로그는 시간 순이라, 덮어쓰면 재시도의 마지막 결과만 남는다
{ last[$3] = $4 }
#]
END { for (id in last) if (last[id] >= 500) print id }' gateway.log | sort > /tmp/failed.ids

# 2) 서비스마다 실패 번호가 보이는지 확인한다. 깊은 쪽부터 보고, 찾은 번호는 목록에서 뺀다
cp /tmp/failed.ids /tmp/left.ids
for s in ledger payments orders gateway; do
  #[ 이 서비스의 로그에서 8자리 16진수 번호를 뽑아 소문자로 바꾸고 중복을 없앤다 (grep -oiE "[0-9a-f]{8}", tr A-F a-f, sort -u)
  #> 서비스마다 적는 모양은 달라도 번호 여덟 글자는 같다
  #| : > /tmp/seen.ids
  grep -oiE '[0-9a-f]{8}' $s.log | tr 'A-F' 'a-f' | sort -u > /tmp/seen.ids
  #]
  echo "$s $(comm -12 /tmp/left.ids /tmp/seen.ids | wc -l)"      # 양쪽에 다 있는 번호의 수
  comm -23 /tmp/left.ids /tmp/seen.ids > /tmp/next.ids           # 아직 못 찾은 번호만 남긴다
  mv /tmp/next.ids /tmp/left.ids
done | sort -k2,2nr | tee /tmp/hops.txt | head -n 1 > /tmp/hop.txt
'''),
    3: dict(file='/srv/lab/p95.sh', runs=['bash /srv/lab/p95.sh', 'cat /tmp/p95_yesterday.txt', 'cat /tmp/p95_today.txt', 'cat /tmp/regress.txt'], end='평균이 가장 많이 오른 곳은 극단값 몇 개가 만든 착시일 수 있다. p95 는 느린 5% 를 빼고 남은 것 가운데 가장 느린 값이라 여러 사람이 겪는 느림을 보여 준다', run=True, code=r'''
#!/bin/bash
cd /srv/lab/t3
for day in yesterday today; do
  # "메서드 경로 응답시간" 만 남긴다
  awk '{
    method = $6; sub(/"/, "", method)
    path = $7
    #[ path 에서 ? 뒤를 지우고(sub), 숫자뿐인 조각 /숫자 를 모두 /:id 로 바꾼다(gsub)
    #> 번호만 다른 주소를 같은 엔드포인트로 묶는 일이다. sub 는 한 번, gsub 는 모두 바꾼다
    sub(/\?.*/, "", path)
    gsub(/\/[0-9]+/, "/:id", path)
    #]
    ms = $NF; sub(/time_ms=/, "", ms)
    if (ms != "-") print method, path, ms
  }' $day.log | sort -k1,1 -k2,2 -k3,3n | awk '
  # 엔드포인트별로 작은 값부터 들어온다. 값을 모았다가 엔드포인트가 바뀌면 p95 를 낸다
  function flush(  r) {
    if (n == 0) return
    #[ 순위 r 을 ceil(0.95 * n) 으로 구한다. 정수로는 int((95 * n + 99) / 100) 이다
    #> 정렬해 둔 값의 r 번째가 p95 다
    #| r = 1
    r = int((95 * n + 99) / 100)
    #]
    print key, v[r]
    n = 0
  }
  $1 " " $2 != key { flush(); key = $1 " " $2 }
  { v[++n] = $3 }
  END { flush() }' > /tmp/p95_$day.txt
done
# 오늘 p95 / 어제 p95 가 가장 큰 줄
awk 'NR == FNR { old[$1 " " $2] = $3; next }
{ ratio = $3 / old[$1 " " $2]; if (ratio > best) { best = ratio; line = $0 } }
END { print line }' /tmp/p95_yesterday.txt /tmp/p95_today.txt > /tmp/regress.txt
'''),
    5: dict(file='/srv/lab/new_error.sh', runs=['bash /srv/lab/new_error.sh', 'cat /tmp/new_error.txt'], end='많이 찍히는 오류가 새 오류는 아니다. 문장의 종류로 견주면 줄 수가 적어도 처음 나온 오류를 찾을 수 있다', run=True, code=r'''
#!/bin/bash
cd /srv/lab/t5
# ERROR 줄에서 [worker-N] 뒤의 메시지만 남기고, 숫자만 다른 메시지가 같은 글이 되게 만든다
norm() {
  #[ 숫자가 이어진 곳을 모두 N 한 글자로 바꾼다 (sed -E 의 s/[0-9]+/N/g)
  #> 번호와 주소가 사라지면 같은 오류는 같은 문장이 된다
  #| grep ' ERROR ' "$1" | sed 's/^.*\[worker-[0-9]*\] //'
  grep ' ERROR ' "$1" | sed 's/^.*\[worker-[0-9]*\] //' | sed -E 's/[0-9]+/N/g'
  #]
}
norm yesterday.log | sort -u > /tmp/old.sig
norm today.log | sort -u > /tmp/new.sig
#[ 오늘 목록에만 있는 문장을 /tmp/only.sig 에 담는다. comm -13 은 둘째 파일에만 있는 줄을 보여 준다
#> 어제 한 번이라도 나온 오류는 아무리 늘었어도 여기서 빠진다
#| : > /tmp/only.sig
comm -13 /tmp/old.sig /tmp/new.sig > /tmp/only.sig
#]
cat /tmp/only.sig
# 그 문장과 같은 오늘의 줄 수와 첫 시각. paste 로 "시각<탭>문장" 을 나란히 붙인다
paste <(grep ' ERROR ' today.log | cut -d' ' -f2) <(norm today.log) |
  grep -F -f /tmp/only.sig | cut -f1 | sort > /tmp/times.txt
echo "$(wc -l < /tmp/times.txt) $(head -n 1 /tmp/times.txt)" > /tmp/new_error.txt
'''),
    6: dict(file='/srv/lab/root.sh', runs=['bash /srv/lab/root.sh', 'cat /tmp/causes.txt', 'cat /tmp/root.txt'], end='grep "Caused by" 로 세면 중간 원인과 WARN 기록까지 섞인다. 스택 트레이스는 아래로 갈수록 처음 원인에 가깝다', run=True, code=r'''
#!/bin/bash
awk '
# 기록 하나가 끝났을 때: 근본 원인을 하나 센다
function flush() {
  if (error && cause != "") count[cause]++
  cause = ""
}
/^[0-9][0-9][0-9][0-9]-/ {          # 날짜로 시작하면 새 기록의 첫 줄
  flush()
  error = ($3 == "ERROR")
  next
}
/^Caused by: / {
  #[ 예외 이름($3)에서 끝의 콜론을 떼어 cause 에 담는다 (sub(/:$/, "", 변수)). 앞의 값은 덮어쓴다
  #> 만날 때마다 덮어쓰면 기록이 끝났을 때 맨 마지막 Caused by 가 남는다
  cause = $3
  sub(/:$/, "", cause)
  #]
  next
}
/^[A-Za-z]/ {
  #[ 맨 위 예외 줄이다. cause 가 아직 비어 있을 때만 예외 이름($1)을 콜론을 떼고 담는다
  #> Caused by 가 하나도 없는 기록은 이 값이 그대로 근본 원인이 된다
  if (cause == "") { cause = $1; sub(/:$/, "", cause) }
  #]
}
END { flush(); for (c in count) print c, count[c] }' /srv/lab/t6/app.log | sort -k2,2nr > /tmp/causes.txt
head -n 1 /tmp/causes.txt > /tmp/root.txt
'''),
    7: dict(file='/srv/lab/gap.sh', runs=['bash /srv/lab/gap.sh', 'cat /tmp/gap.txt'], end='이런 구간은 오류 줄을 찾아서는 나오지 않는다. 서비스가 규칙적으로 줄을 남긴다면 조용한 것 자체가 신호다', run=True, code=r'''
#!/bin/bash
# 모든 파일의 시각을 "초 시:분:초" 로 바꿔 초 순서로 놓는다 (zcat -f 는 압축 안 된 파일도 읽는다)
zcat -f /srv/lab/t7/app.log* | awk '{
  split($2, t, ":")
  #[ 시(t[1])·분(t[2])·초(t[3])를 하루가 시작된 뒤의 초로 바꿔 sec 에 담는다
  #> 숫자로 바꿔야 빼기를 할 수 있다
  #| sec = 0
  sec = t[1] * 3600 + t[2] * 60 + t[3]
  #]
  print sec, $2
}' | sort -n | awk '
NR > 1 {
  #[ 앞 줄과의 차이($1 - prev)가 지금까지의 최대 max 보다 크면, max 와 앞 줄의 시각 at = prevtime 을 바꾼다
  #> 멈춘 구간은 줄이 없는 곳이라, 이웃한 두 줄의 차이로만 보인다
  if ($1 - prev > max) { max = $1 - prev; at = prevtime }
  #]
}
{ prev = $1; prevtime = $2 }
END { print at, max }' > /tmp/gap.txt
'''),
})

if __name__ == '__main__':
    preview(b)
