import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 812: 단원 52(명령어 한 줄씩 2: 로그·쉘·텍스트)의 짝 실습. 장애 때 로그에서 "결론"을 내는 일곱 가지 상황을 직접 해 본다.
# 데이터는 모두 setup 의 perl 이 실행할 때마다 무작위로 만들고, 스크립트를 만들게 하는 과제(2~5·7)는 체크가 채점 때 새 데이터를 만들어 학습자 스크립트로 돌려 본다(외워 쓴 답·고정 출력은 통과하지 못한다).
# 한계: 값을 직접 읽어 답하는 과제(1·6)는 체크가 같은 파일을 다시 읽는다. 입력을 고쳐 맞추는 것은 root 전용 해시 파일(/var/lib/lab-cache/h812_N)을 처음 비교해 막는다(학습자도 root 라 하드 방어는 아님).
# 비교한 기존 세트(리눅스 terminal 전체 + 같은 단원 144·264 퀴즈 + 형제 파일 641~810):
#  516·577·782·796(지운 파일을 쥔 프로세스·디스크 찬 원인) — 이 세트는 일부러 다시 하지 않음. 546·677·708(logrotate·회전 스크립트·mv 로 치운 로그+HUP) 도 다시 하지 않음.
#  662(시간대별 오류 수·회전 gz 시간순·서울 시각 구간), 651(두 시각 사이 로그), 762(시각 표기 제각각인 세 로그의 첫 ERROR), 795(분당 에러율·요청 번호로 마지막 서비스·p95·영향 사용자 수·새 오류·스택 근본 원인·로그 공백),
#  804(시계가 틀어진 서버 찾기), 698(ssh 실패 IP 순위·시작/종료 짝·서버별 마지막 상태), 689(스택 트레이스째 ERROR 뽑기), 718(두 줄 한 기록), 719(달 이름 정렬·같은 시각 안정 병합), 738(dmesg 부팅 후 초·ms/s 섞인 시간),
#  806(겹치는 cron 스케줄·밤마다 도는 작업), 700·659(로그 따라 읽기·회전 gz 에러 합산), 541·547(부팅 로그·blame), 544(로그인한 적 없는 계정), 754·680(분포·상태 코드 비율).
# 새 점:
#  1) 시(時)마다 같은 분에 되풀이되는 오류 폭주 → crontab 분 칸(범위/간격 표기)을 풀어 정확히 같은 시각에 도는 작업 하나를 지목(806 은 스케줄끼리의 겹침·결과 파일, 여기는 로그의 주기와 스케줄의 대응. 한 번뿐인 큰 폭주·같은 간격 다른 시작 분·같은 분 시간당 1회가 함정)
#  2) 배포 로그와 앱 로그를 시각으로 이어 "버전별 에러 비율" — 실패한 배포는 버전이 안 바뀜, 롤백으로 같은 버전이 두 구간, 첫 배포 전 줄은 제외, 건수 대신 비율(795:1 은 분당 에러율, 여기는 두 파일의 구간 조인)
#  3) last -F 형식 접속 기록에서 "그 순간 접속 중이던 계정"(구간 포함 판정) — 자정 넘김·still logged in·reboot 줄·콘솔 접속(접속지 칸 없음), 시작은 포함·끝은 제외
#  4) 시작 날짜로 파일 이름을 정해 자정 뒤에도 같은 파일에 쓴 로그를 날짜별 파일로 다시 나누기 — 스택 줄은 앞 기록을 따라가고, 재시작으로 생긴 날짜 파일과 합쳐도 시각 순서 유지, 다시 돌려도 같은 결과(795:7 은 공백 찾기, 662 는 시간대별 개수)
#  5) 프록시 뒤 접속 로그에서 첫 칸이 아니라 X-Forwarded-For 첫 주소로 분당 "서로 다른 실패 사용자" 수가 N 이상인 분(795:4 는 장애 구간 전체의 사용자 수, 여기는 분 단위 임계값·한 사용자 폭주·프록시 주소·4xx 가 함정)
#  6) 한 파일에 이어진 여러 부팅에서 정상 종료 줄이 없이 끝난 부팅을 찾아 그 다음 부팅의 시작 시각을 모으기(738·541 은 dmesg 초·부팅 로그 읽기. "shutting down" 낱말이 든 다른 줄이 함정)
#  7) START/END 로그에서 동시에 처리 중이던 요청의 최댓값과 처음 닿은 시각(스위프 라인) — 같은 시각이면 END 먼저, END 없는 요청·START 없는 END 처리(795:2 는 요청 번호 추적, 698 은 짝지어 소요 시간)
#  퀴즈: copytruncate 의 손실 가능 구간, 분 단위로 묶는 글자 수, 두 로그 합쳐 읽는 순서.
# 샌드박스(etude-linux, Ubuntu 22.04): awk 는 mawk(gawk 없음), perl 있음, logrotate·lsof 없음. 학습자는 root. 이미지에 tzdata 가 없어 모든 시각은 UTC.
# last 의 binary wtmp 는 CPU 구조마다 레코드 크기가 달라 쓰지 않고, 실제 `last -F` 출력 모양의 텍스트 파일로 대신한다.

LAB = "rm -rf /srv/lab /tmp/culprit.txt /tmp/unclean.txt /tmp/.l812_*; mkdir -p /srv/lab /var/lib/lab-cache"
def PL(name, code): return "cat > /tmp/.l812_%s.pl <<'PL_EOF'\n%s\nPL_EOF\n" % (name, code)
def HASHSET(n, files): return "( %s ) | sha256sum | cut -c1-64 > /var/lib/lab-cache/h812_%d; chmod 600 /var/lib/lab-cache/h812_%d\n" % (files, n, n)
def HASHCHK(n, files): return '[ "$( ( %s ) | sha256sum | cut -c1-64 )" = "$(cat /var/lib/lab-cache/h812_%d 2>/dev/null)" ]' % (files, n)

T1_SETUP = r'''use strict; use POSIX qw(strftime);
srand(time ^ ($$ << 8));
my @names = qw(asset-sync stats-rollup mail-flush cache-warm report-build session-purge);
for (my $i = $#names; $i > 0; $i--) { my $j = int(rand($i + 1)); @names[$i, $j] = @names[$j, $i]; }
my $o = 2 + int(rand(9));
my @roles = (
  "$o-59/15 * * * *",
  "*/15 * * * *",
  "*/10 * * * *",
  "$o * * * *",
  join(",", map { $o + 15 * $_ } 0 .. 3) . " 3 * * *",
  "$o," . ($o + 30) . " * * * *",
);
mkdir "/srv/lab/cron.d";
for my $i (0 .. 5) {
  open my $f, '>', "/srv/lab/cron.d/$names[$i]" or die;
  print $f "# managed by ops\n$roles[$i] root /usr/local/bin/$names[$i]\n";
  close $f;
}
my @L;
my @info = ("GET /api/items 200 12ms", "GET /api/orders 200 48ms", "cache hit ratio 0.93", "worker 2 idle", "POST /api/cart 201 31ms", "healthcheck ok", "GET /static/app.js 304 2ms", "queue depth 3");
for my $h (1 .. 6) { for my $s (map { $_ * 30 } 0 .. 119) {
  my $t = $h * 3600 + $s + int(rand(25)); push @L, [$t, "INFO " . $info[int(rand(@info))]];
} }
for (1 .. 18) { my $t = (1 + int(rand(6))) * 3600 + int(rand(3600)); push @L, [$t, "WARN slow response " . (800 + int(rand(900))) . "ms"]; }
my %burstmin = map { $_ => 1 } map { $o + 15 * $_ } 0 .. 3;
my $n = 0;
while ($n < 7) { my $h = 1 + int(rand(6)); my $m = int(rand(60)); next if $burstmin{$m} || $m == 41 || $m == 42; push @L, [$h * 3600 + $m * 60 + int(rand(60)), "ERROR connection reset by peer"]; $n++; }
for my $h (1 .. 6) { for my $k (0 .. 3) { my $m = $o + 15 * $k; my $c = 6 + int(rand(9));
  for (1 .. $c) { push @L, [$h * 3600 + $m * 60 + int(rand(40)), "ERROR upstream timeout after 30s"]; } } }
for (1 .. 45) { push @L, [3 * 3600 + 41 * 60 + 5 + int(rand(45)), "ERROR disk write failed: retry exhausted"]; }
@L = sort { $a->[0] <=> $b->[0] } @L;
open my $f, '>', "/srv/lab/app.log" or die;
for my $e (@L) { my $t = $e->[0]; printf $f "2026-11-26 %02d:%02d:%02d %s\n", int($t / 3600), int($t % 3600 / 60), $t % 60, $e->[1]; }
close $f;'''
T1_CHECK = r'''use strict;
my %cnt; open my $f, '<', '/srv/lab/app.log' or exit 1;
while (<$f>) { my @a = split ' ', $_, 4; next unless @a >= 3 && $a[2] eq 'ERROR'; my ($h, $m) = (substr($a[1], 0, 2), substr($a[1], 3, 2)); $cnt{$m}{$h}++; }
my %B; for my $m (keys %cnt) { my $hrs = grep { $cnt{$m}{$_} >= 5 } keys %{$cnt{$m}}; $B{$m + 0} = 1 if $hrs >= 3; }
my $want = join(',', sort { $a <=> $b } keys %B);
sub expand { my ($s) = @_; my %r; for my $p (split /,/, $s) { my ($rng, $st) = split m{/}, $p; $st ||= 1; my ($a, $b);
  if ($rng eq '*') { ($a, $b) = (0, 59) } elsif ($rng =~ /^(\d+)-(\d+)$/) { ($a, $b) = ($1, $2) } else { $a = $rng; $b = defined($st) && $p =~ m{/} ? 59 : $rng }
  for (my $x = $a; $x <= $b; $x += $st) { $r{$x + 0} = 1 } } return join(',', sort { $a <=> $b } keys %r); }
my @match;
for my $file (glob '/srv/lab/cron.d/*') { open my $c, '<', $file or next;
  while (<$c>) { next if /^\s*#/ || !/\S/; my @t = split ' '; next unless $t[1] eq '*'; push @match, $file =~ s{.*/}{}r if expand($t[0]) eq $want; } }
exit 1 unless @match == 1;
open my $g, '<', '/tmp/culprit.txt' or exit 1; my $ans = <$g> // ''; $ans =~ s/\s+//g; $ans =~ s{.*/}{};
exit($ans eq $match[0] ? 0 : 1);'''
T2_GEN = r'''use strict;
# usage: perl t2_gen.pl SEED DIR  -> writes DIR/deploy.log, DIR/app.log, prints correct version
my ($seed, $dir) = @ARGV;
my $REF = $seed eq 'ref';
sub ts { my $m = shift; sprintf "2026-11-26 %02d:%02d:%02d", int($m / 3600), int($m % 3600 / 60), $m % 60 }
sub analyze {
  my ($dep, $app, $mode) = @_;   # mode: ok | failedswitch | norollback | prefirst | count
  my @ch; my $cur;
  for my $d (@$dep) { my ($t, $kind, $v, $st) = @$d;
    if ($kind eq 'deploy' && $st eq 'ok') { push @ch, [$t, $v] }
    elsif ($kind eq 'deploy' && $st eq 'failed' && $mode eq 'failedswitch') { push @ch, [$t, $v] }
    elsif ($kind eq 'rollback' && $mode ne 'norollback') { push @ch, [$t, $v] } }
  my (%tot, %err); my $i = 0;
  for my $a (@$app) { my ($t, $lv) = @$a;
    $i++ while $i < @ch && $ch[$i][0] <= $t;
    my $v = $i == 0 ? ($mode eq 'prefirst' ? $ch[0][1] : undef) : $ch[$i - 1][1];
    next unless defined $v; $tot{$v}++; $err{$v}++ if $lv eq 'ERROR' || ($mode eq 'anyword' && $a->[2]); }
  my ($best, $bv) = (-1, '');
  for my $v (sort keys %tot) { my $r = $mode eq 'count' ? ($err{$v} || 0) : ($err{$v} || 0) / $tot{$v}; if ($r > $best) { $best = $r; $bv = $v } }
  return $bv;
}

if ($REF) {
  my (@dep, @app);
  sub secs { my @p = split /[ :]/, $_[0]; $p[1] * 3600 + $p[2] * 60 + $p[3] }
  open my $d, '<', "$dir/deploy.log" or exit 1; while (<$d>) { my @f = split ' '; push @dep, [secs("$f[0] $f[1]"), $f[2], $f[3], $f[4] // ''] }
  open my $a, '<', "$dir/app.log" or exit 1; while (<$a>) { my @f = split ' '; push @app, [secs("$f[0] $f[1]"), $f[2]] }
  print analyze(\@dep, \@app, 'ok'), "\n"; exit 0;
}
my @pool = qw(v2.3.0 v2.3.1 v2.4.0 v2.4.1 v2.5.0 v3.0.0 v3.0.1 v3.1.0);
my ($dep, $app, $ans);
for my $try (0 .. 6000) {
  srand($seed * 1000 + $try);
  my @p = @pool; for (my $i = $#p; $i > 0; $i--) { my $j = int(rand($i + 1)); @p[$i, $j] = @p[$j, $i]; }
  my ($v1, $v2, $v3, $vf) = @p[0 .. 3];
    my @seq = ([$v1, 'deploy'], [$v2, 'deploy'], [$v3, 'deploy'], [$v2, 'rollback']);
  my $t = 9 * 3600 + int(rand(600)); my @dep; my @app;
  # lines before first deploy
  for (1 .. 40 + int(rand(30))) { push @app, [$t - 3000 + int(rand(2900)), rand() < 0.85 ? "ERROR" : "INFO"] }
  my $failwin = int(rand(4));
  for my $w (0 .. $#seq) {
    my ($v, $kind) = @{$seq[$w]}; my $dur = (25 + int(rand(170))) * 60; my ($pa, $pb) = (0.03 + rand(0.55), 0.03 + rand(0.55)); my $mid = $t + int($dur / 2);
    push @dep, [$t, $kind, $v, 'ok'];
    my $n = int($dur / 60 * (0.6 + rand(1.2)));
    for (1 .. $n) { my $lt = $t + int(rand($dur)); my $r = rand(); my $lvl = $r < ($lt < $mid ? $pa : $pb) ? "ERROR" : ($r < 0.4 ? "WARN" : "INFO"); push @app, [$lt, $lvl, ($lvl eq "INFO" && rand() < 0.4) ? 1 : 0] }
    push @dep, [$mid + int(rand(120)) - 60, "deploy", $vf, "failed"] if $w == $failwin;
    $t += $dur;
  }
  @dep = sort { $a->[0] <=> $b->[0] } @dep; @app = sort { $a->[0] <=> $b->[0] } @app;
  next if $dep[0][0] >= $app[$#app][0];
  my $c = analyze(\@dep, \@app, 'ok');
  my $bad = 0;
  for my $m (qw(failedswitch norollback prefirst count anyword)) { $bad++ if analyze(\@dep, \@app, $m) eq $c }
  next if $bad;
  # margin: second best rate must be 0.04 lower
  my (%tot, %err); my @ch = map { [$_->[0], $_->[2]] } grep { ($_->[1] eq 'deploy' && $_->[3] eq 'ok') || $_->[1] eq 'rollback' } @dep; my $i = 0;
  for my $a (@app) { $i++ while $i < @ch && $ch[$i][0] <= $a->[0]; next if $i == 0; my $v = $ch[$i - 1][1]; $tot{$v}++; $err{$v}++ if $a->[1] eq 'ERROR' }
  my @r = sort { $b <=> $a } map { ($err{$_} || 0) / $tot{$_} } keys %tot; next if $r[0] - $r[1] < 0.04;
  ($dep, $app, $ans) = (\@dep, \@app, $c); last;
}
die "no dataset" unless $ans;
open my $d, '>', "$dir/deploy.log" or die; for my $e (@$dep) { my ($t, $k, $v, $st) = @$e; print $d ts($t), $k eq 'deploy' ? " deploy $v $st\n" : " rollback $v\n" } close $d;
my @msg = ('GET /api/items 200', 'POST /api/cart 201', 'cache refreshed', 'GET /health 200');
my @emsg = ('payment timeout after 30s', 'db connection refused', 'upstream returned 502');
open my $a, '>', "$dir/app.log" or die;
for my $e (@$app) { my ($t, $lv) = @$e; my $m = $lv eq 'ERROR' ? $emsg[int(rand(@emsg))] : $lv eq 'WARN' ? 'slow query 1200ms' : ($e->[2] ? 'retry succeeded after ERROR 502' : $msg[int(rand(@msg))]);
  print $a ts($t), " $lv $m\n" } close $a;
print "$ans\n";'''
T3_GEN = r'''use strict; use Time::Local; use POSIX qw(strftime);
# usage: perl t3_gen.pl SEED DIR [sample]  -> DIR/logins.txt (last -F style), DIR/cases (time<TAB>users...)
my ($seed, $dir, $sample) = @ARGV; srand($seed);
my @users = qw(alice bob carol dave erin frank grace heidi);
my $base = timegm(0, 0, 0, 24, 10, 2026);
sub fmt { strftime("%a %b %e %H:%M:%S %Y", gmtime($_[0])) }
sub dur { my $d = $_[0]; my ($days, $h, $m) = (int($d / 86400), int($d % 86400 / 3600), int($d % 3600 / 60)); $days ? sprintf("%d+%02d:%02d", $days, $h, $m) : sprintf("%02d:%02d", $h, $m) }
my @S;
for (1 .. 26) { my $s = $base + int(rand(3 * 86400)); $s -= $s % 60 if rand() < 0.5; my $e = $s + 60 * (5 + int(rand(600)));
  push @S, { u => $users[int(rand(@users))], s => $s, e => $e, tty => rand() < 0.15 ? 'tty1' : 'pts/' . int(rand(4)), host => '192.0.2.' . (10 + int(rand(20))) }; }
for (1 .. 2) { push @S, { u => $users[int(rand(@users))], s => $base + 2 * 86400 + int(rand(80000)), e => undef, tty => 'pts/' . int(rand(4)), host => '192.0.2.' . (10 + int(rand(20))) } }
for my $x (@S) { $x->{host} = '' if $x->{tty} eq 'tty1' }
my @R = map { { u => 'reboot', s => $base + $_ * 86400 + 3600 * int(rand(20)), tty => 'system boot', host => '5.15.0-91-generi' } } 0 .. 2;
for my $r (@R) { $r->{e} = rand() < 0.6 ? $r->{s} + 3600 * (3 + int(rand(30))) : undef }
my @all = sort { $b->{s} <=> $a->{s} } (@S, @R);
open my $o, '>', "$dir/logins.txt" or die;
for my $x (@all) { my $left = sprintf("%-8.8s %-12.12s %-16.16s %s", $x->{u}, $x->{tty}, $x->{host}, fmt($x->{s}));
  if (defined $x->{e}) { print $o "$left - ", fmt($x->{e}), "  (", dur($x->{e} - $x->{s}), ")\n" }
  else { print $o "$left   ", ($x->{u} eq 'reboot' ? 'still running' : 'still logged in'), "\n" } }
print $o "\nwtmp begins ", fmt($base), "\n"; close $o;
exit if $sample;
my @T; my @p = grep { defined $_->{e} } @S;
push @T, $p[int(rand(@p))]{s}, $p[int(rand(@p))]{e}, $base - 7200, $base + 86400 + int(rand(2 * 86400)), $p[int(rand(@p))]{s} + 1 + int(rand(3000));
open my $c, '>', "$dir/cases" or die;
for my $t (@T) { my %u; for my $x (@S) { $u{$x->{u}} = 1 if $x->{s} <= $t && (!defined $x->{e} || $t < $x->{e}) }
  print $c strftime("%Y-%m-%d %H:%M:%S", gmtime($t)), "\t", join(' ', sort keys %u), "\n" }
close $c;'''
T4_GEN = r'''use strict; use Time::Local; use POSIX qw(strftime);
# usage: perl t4_gen.pl SEED DIR -> DIR/app-*.log (broken), DIR.expect/app-*.log
my ($seed, $dir) = @ARGV; srand($seed);
my $d0 = timegm(0, 0, 0, 3 + int(rand(20)), 10, 2026); my $nd = 2 + int(rand(2));
my $restart = $d0 + 86400 + 3600 * (4 + int(rand(5)));
my $stop = $d0 + 86400 * $nd + 3600 * (3 + int(rand(6)));
my @msg = ("GET /api/items 200", "POST /api/cart 201", "cache refreshed", "worker 2 idle", "GET /health 200", "queue depth 4");
my @rec; my $seq = 0;
for (my $t = $d0 + 600; $t < $stop; $t += 120 + int(rand(2000))) {
  my $iserr = rand() < 0.15; my @lines = (strftime("%Y-%m-%d %H:%M:%S", gmtime($t)) . ($iserr ? " ERROR " : " INFO ") . ($iserr ? "unhandled exception in handler" : $msg[int(rand(@msg))]) . " seq=" . ++$seq);
  if ($iserr) { push @lines, "    at com.example.Handler.run(Handler.java:" . (10 + int(rand(80))) . ")" for 1 .. 1 + int(rand(3)) }
  push @rec, { t => $t, lines => \@lines };
}
# make sure a multi-line error sits right before each midnight and the first record after it exists
for my $k (1 .. $nd) { my $t = $d0 + 86400 * $k - 30 - int(rand(40)); my @l = (strftime("%Y-%m-%d %H:%M:%S", gmtime($t)) . " ERROR unhandled exception in handler seq=" . ++$seq, "    at com.example.Handler.run(Handler.java:42)", "    at com.example.Main.main(Main.java:7)"); push @rec, { t => $t, lines => \@l }; }
@rec = sort { $a->{t} <=> $b->{t} } @rec;
my $n = 0; for my $r (@rec) { $r->{lines}[0] =~ s/seq=\d+/seq=@{[++$n]}/ }
sub dname { strftime("%Y-%m-%d", gmtime($_[0])) }
mkdir $dir; mkdir "$dir.expect";
my (%out, %exp);
for my $r (@rec) { my $d = dname($r->{t}); push @{$exp{$d}}, @{$r->{lines}};
  my $day = int(($r->{t} - $d0) / 86400);
  my $file = $r->{t} < $restart ? dname($d0) : dname($restart);   # writer 1 keeps the first day's file; the restarted one keeps its start day's file
  push @{$out{$file}}, @{$r->{lines}}; }
for my $h ([\%out, $dir], [\%exp, "$dir.expect"]) { my ($m, $p) = @$h; for my $d (keys %$m) { open my $o, '>', "$p/app-$d.log" or die; print $o "$_\n" for @{$m->{$d}}; close $o } }'''
T5_GEN = r'''use strict;
# usage: perl t5_gen.pl SEED FILE N -> FILE (access log), prints expected minutes (HH:MM per line)
my ($seed, $file, $N) = @ARGV; my $REF = $seed eq 'ref'; srand($REF ? 1 : $seed);
my @L;
unless ($REF) {
my @paths = qw(/api/items /api/orders /api/cart /static/app.js /login /health);
my @proxy = ('10.0.0.2', '10.0.0.3');
my @ua = ('Mozilla/5.0 (X11; Linux x86_64)', 'curl/7.81.0', 'okhttp/4.9.3', 'python-requests/2.28');
my @clients = map { '198.51.100.' . (10 + $_) } 0 .. 60; my @direct = ('192.0.2.50', '192.0.2.51');
sub line { my ($sec, $client, $status, $viaproxy) = @_;
  my $p = $proxy[int(rand(2))]; my ($ra, $xff);
  if ($viaproxy) { $ra = $p; $xff = rand() < 0.5 ? "$client, $p" : $client } else { $ra = $client; $xff = '-' }
  push @L, [$sec, sprintf('%s - - [26/Nov/2026:%02d:%02d:%02d +0000] "%s %s HTTP/1.1" %d %d "-" "%s" "%s"', $ra, int($sec / 3600), int($sec % 3600 / 60), $sec % 60, rand() < 0.8 ? 'GET' : 'POST', $paths[int(rand(@paths))], $status, 100 + int(rand(5000)), $ua[int(rand(@ua))], $xff)]; }
# background traffic: 10:00-11:59
for my $m (0 .. 119) { my $base = 36000 + $m * 60; for (1 .. 6 + int(rand(10))) { line($base + int(rand(60)), $clients[int(rand(@clients))], (200, 200, 200, 304, 404, 499)[int(rand(6))], 1) } }
# planted minutes
my %used; my @mins = grep { $_ % 3 == 1 } 0 .. 119;
for my $i (0 .. 17) { my $m = $mins[$i]; my $base = 36000 + $m * 60; my $kind = $i % 6; my $c;
  if ($kind == 0) { $c = $N } elsif ($kind == 1) { $c = $N - 1 } elsif ($kind == 2) { $c = $N + 1 + int(rand(4)) } elsif ($kind == 3) { $c = 1 } elsif ($kind == 4) { $c = 0 } else { $c = $N + int(rand(2)) }
  if ($kind == 3) { my $cl = $clients[int(rand(@clients))]; line($base + int(rand(60)), $cl, (500, 502, 503)[int(rand(3))], 1) for 1 .. 30 + int(rand(20)) }
  elsif ($kind == 4) { line($base + int(rand(60)), $clients[int(rand(@clients))], (404, 403, 499, 429)[int(rand(4))], 1) for 1 .. 20 + int(rand(10)) }
  else { my @pick = (@clients)[map { $_ } 0 .. 60]; for (my $j = $pick[0]; 0;) {}
    my %seen; my @cs; while (@cs < $c) { my $cl = $clients[int(rand(@clients))]; next if $seen{$cl}++; push @cs, $cl }
    for my $cl (@cs) { for (1 .. 1 + int(rand(3))) { line($base + int(rand(60)), $cl, (500, 502, 503, 504)[int(rand(4))], 1) } }
    for (1 .. 4) { line($base + int(rand(60)), $clients[int(rand(@clients))], (200, 404)[int(rand(2))], 1) } } }
# direct clients (no proxy header) with 5xx in a couple of minutes
for my $m (2, 60) { my $base = 36000 + $m * 60; for my $cl (@direct) { line($base + int(rand(60)), $cl, 500, 0) } }
@L = sort { $a->[0] <=> $b->[0] } @L;
open my $o, '>', $file or die; print $o $_->[1], "\n" for @L; close $o;
}
if ($REF) { open my $f, '<', $file or exit 1; while (<$f>) { chomp; push @L, [0, $_] } }
my (%cnt, %seen);
for my $e (@L) { my $l = $e->[1]; my ($pre, $req, $rest, $ref, $sp, $ua, $sp2, $xff) = split /"/, $l; my ($st) = $rest =~ /^\s*(\d+)/; next unless $st >= 500 && $st <= 599;
  my ($hm) = $pre =~ /:(\d\d:\d\d):\d\d /; my ($cl) = $pre =~ /^(\S+)/; $cl = (split /,/, $xff)[0] if $xff ne '-'; $cnt{$hm}++ unless $seen{"$hm $cl"}++; }
print "$_\n" for sort grep { $cnt{$_} >= $N } keys %cnt;'''
T6_SETUP = r'''use strict; use Time::Local; use POSIX qw(strftime);
srand(time ^ ($$ << 8));
my $t = timegm(0, 0, 2, 12 + int(rand(8)), 10, 2026);
my $boots = 5 + int(rand(3)); my @clean;
my $unc = 0; for my $b (0 .. $boots - 2) { $clean[$b] = rand() < 0.5 ? 0 : 1; $unc += !$clean[$b] }
if ($unc == 0) { $clean[1] = 0 } elsif ($unc == $boots - 1) { $clean[0] = 1 }
my @svc = ('sshd[%d]: Accepted publickey for ops from 192.0.2.%d port %d ssh2', 'CRON[%d]: (root) CMD (/usr/local/bin/rotate-stats)', 'systemd[1]: Started Session %d of user ops.', 'app[%d]: shutting down worker %d (reload)', 'kernel: [%d.%03d] eth0: link up', 'nginx[%d]: 192.0.2.%d "GET /health" 200', 'app[%d]: queue depth %d');
open my $o, '>', '/srv/lab/messages' or die;
sub ln { my ($tt, $m) = @_; print $o strftime("%b %e %H:%M:%S", gmtime($tt)), " web1 $m\n" }
for my $b (0 .. $boots - 1) {
  ln($t, "kernel: [    0.000000] Linux version 5.15.0-91-generic (buildd\@lcy02-amd64-045) (gcc (Ubuntu 11.4.0-1ubuntu1~22.04) 11.4.0) #101-Ubuntu SMP");
  ln($t + 1, "kernel: [    0.000000] Command line: BOOT_IMAGE=/boot/vmlinuz-5.15.0-91-generic root=UUID=0a1b2c3d ro quiet");
  ln($t + 9, "systemd[1]: Reached target Multi-User System.");
  my $n = 18 + int(rand(20));
  for (1 .. $n) { $t += 20 + int(rand(900)); my $f = $svc[int(rand(@svc))]; my $m = sprintf($f, 200 + int(rand(3000)), 1 + int(rand(200)), 20000 + int(rand(40000))); ln($t, $m) }
  if ($b < $boots - 1) {
    if ($clean[$b]) { $t += 5; ln($t, "systemd[1]: Shutting down."); }
    else { $t += 2 + int(rand(400)); ln($t, "watchdog[88]: Shutting down."); }
    $t += 60 + int(rand(600)); } }
close $o;'''
T6_CHECK = r'''use strict;
open my $f, '<', '/srv/lab/messages' or exit 1; my ($n, $clean, @want) = (0, 0);
while (<$f>) { if (/kernel: \[\s*0\.000000\] Linux version/) { if ($n && !$clean) { my @p = split ' '; push @want, "$p[0] $p[1] $p[2]" } $n++; $clean = 0 } $clean = 1 if /systemd\[1\]: Shutting down\.$/ }
exit 1 unless @want;
open my $g, '<', '/tmp/unclean.txt' or exit 1; my @got; while (<$g>) { s/\s+/ /g; s/^ //; s/ $//; push @got, $_ if length }
my @w = map { s/\s+/ /gr } @want;
exit(join("|", @got) eq join("|", @w) ? 0 : 1);'''
T7_GEN = r'''use strict;
# usage: perl t7_gen.pl SEED FILE -> FILE (START/END log), prints "peak time"
my ($seed, $file) = @ARGV; my $REF = $seed eq 'ref'; srand($REF ? 1 : $seed);
sub tm { my $ms = shift; sprintf("2026-11-26 10:%02d:%02d.%03d", int($ms / 60000), int($ms % 60000 / 1000), $ms % 1000) }
my @ev; my $id = 1000;
unless ($REF) {
my $nreq = 250 + int(rand(100));
for (1 .. $nreq) { my $s = 100 * int(rand(1200)); my $d = 100 * (1 + int(rand(25)));
  my $rid = 'r' . ++$id; push @ev, [$s, 'START', $rid]; my $r = rand(); if ($r < 0.03) { } else { push @ev, [$s + $d, 'END', $rid] } }
my $bs = 4000 + 100 * int(rand(1000));
for (1 .. 45 + int(rand(15))) { my $s = $bs + 100 * int(rand(15)); my $d = 100 * (5 + int(rand(30))); my $rid = 'r' . ++$id; push @ev, [$s, 'START', $rid]; push @ev, [$s + $d, 'END', $rid] }
my @fixed;
for my $k (1 .. 14) { my $T = $bs + 400 + 100 * $k; my $x = "r" . ++$id; my $y = "r" . ++$id; push @fixed, [$T - 3000, "START", $x, 0.3], [$T, "END", $x, 0.9], [$T, "START", $y, 0.1], [$T + 4000, "END", $y, 0.3]; }
for (1 .. 3) { push @ev, [100 * int(rand(5)), "END", 'r' . (900 + $_)] }
@ev = map { $_->[1] } sort { $a->[0] <=> $b->[0] } ((map { [$_->[0] + rand() * 0.5, $_] } @ev), (map { [$_->[0] + $_->[3] * 0.5, [@$_[0 .. 2]]] } @fixed));   # equal ms keep random order
open my $o, '>', $file or die; print $o tm($_->[0]), " $_->[1] req=$_->[2]\n" for @ev; close $o;
}
if ($REF) { open my $f, '<', $file or exit 1; while (<$f>) { my @p = split ' '; my ($h, $m, $sec, $ms) = $p[1] =~ /^(\d+):(\d+):(\d+)\.(\d+)/; push @ev, [($m * 60 + $sec) * 1000 + $ms, $p[2], substr($p[3], 4)] } }
my @s = sort { $a->[0] <=> $b->[0] || ($a->[1] eq 'END' ? 0 : 1) <=> ($b->[1] eq 'END' ? 0 : 1) } @ev;
my ($c, $m, $mt) = (0, 0, ''); my %run;
for my $e (@s) { my ($t, $k, $r) = @$e; if ($k eq 'START') { $run{$r} = 1; $c++; if ($c > $m) { $m = $c; $mt = $t } } elsif ($run{$r}) { delete $run{$r}; $c-- } }
print "$m ", substr(tm($mt), 11), "\n";'''

b = SetBuilder(812, '로그 읽고 결론 내기 2: 되풀이되는 폭주의 작업, 버전별 에러 비율, 사고 시각의 접속자, 자정 넘어 쓴 로그, 프록시 뒤 실패 사용자 수, 비정상 부팅, 동시 처리 최대치',
               '앞 단원에서 한 줄씩 읽어 본 로그 도구로, 장애 때 "그래서 무엇이 문제인가" 를 가려내는 연습을 합니다. 시(時)마다 되풀이되는 오류 폭주에서 원인 cron 작업을 지목하고, 배포·롤백이 섞인 기록에서 에러 비율이 가장 높은 버전을 찾고, 사고 시각에 접속해 있던 계정을 가리고, 자정을 넘겨 한 파일에만 쌓인 로그를 날짜별로 나누고, 프록시 뒤에서 분당 서로 다른 실패 사용자 수로 알림 조건을 만들고, 비정상 종료 뒤의 부팅을 모으고, 동시에 처리 중이던 요청의 최대 수를 셉니다. 데이터는 시작할 때마다 새로 만들어지고, 스크립트를 만드는 문제는 채점 때 처음 보는 데이터로 돌려 봅니다.',
               'linux', '리눅스', 52, 90, '🔎',
               [{"title": "crontab(5)", "url": "https://man7.org/linux/man-pages/man5/crontab.5.html"},
                {"title": "last(1)", "url": "https://man7.org/linux/man-pages/man1/last.1.html"},
                {"title": "GNU awk User's Guide", "url": "https://www.gnu.org/software/gawk/manual/gawk.html"},
                {"title": "sort(1)", "url": "https://man7.org/linux/man-pages/man1/sort.1.html"},
                {"title": "logrotate(8)", "url": "https://man7.org/linux/man-pages/man8/logrotate.8.html"}], 812)

# 1
FIND1 = "awk '$3==\"ERROR\" { n[substr($2,1,5)]++ } END { for (k in n) if (n[k] >= 5) print substr(k,4,2) }' /srv/lab/app.log | sort | uniq -c | awk '$1 >= 3 { print $2 }' | sort -n"
b.nt('에러가 몇 분 간격으로 폭주한다: 같은 시각에 되풀이되는 원인 작업 찾기',
     '`/srv/lab/app.log` 는 새벽 1시부터 6시까지의 앱 로그입니다. 한 분 안에 ERROR 줄이 몰리는 때가 여러 번 있는데, 그중 한 번은 그 시각에 딱 한 번뿐이었고 나머지는 **시(時)마다 같은 분에 되풀이**됩니다.\n\n`/srv/lab/cron.d/` 에는 작업별 파일이 여섯 개 있습니다(파일마다 작업 한 줄, 앞의 다섯 칸이 분·시·일·월·요일). 되풀이되는 폭주의 시각과 **정확히 같은 시각에 도는** 작업의 **파일 이름**(경로 말고 이름만)을 `/tmp/culprit.txt` 에 저장하세요.\n\n간격은 같지만 시작 분이 다른 작업, 시작 분은 같지만 도는 횟수가 다른 작업도 섞여 있습니다.',
     'ERROR 줄만 awk 로 골라 시각의 "분" 부분만 뽑은 뒤 sort | uniq -c 로 세어, 몇 시간에 걸쳐 나오는지 보세요. 그다음 각 작업 줄이 한 시간 중 어느 분들에 도는지 풀어 쓰면 비교할 수 있습니다. 분 칸의 범위와 간격 표기는 crontab(5) 설명서에 있습니다.',
     FIND1 + "\ngrep -H -v '^#' /srv/lab/cron.d/*\nm=$(" + FIND1 + " | head -n 1)\nm=$(expr $m + 0)\nbasename \"$(grep -l \"^$m-59/15 \" /srv/lab/cron.d/*)\" > /tmp/culprit.txt\ncat /tmp/culprit.txt\n\n# 폭주가 시마다 되풀이되는 분을 찾고(처음 것이 시작 분, 15분 간격), 분 칸이 '시작분-59/15' 인 작업이 정확히 그 분들에 돈다. */15 는 0·15·30·45 분이라 시작이 다르고, 시작 분만 쓴 줄은 한 시간에 한 번이다",
     LAB + "\n" + PL('s1', T1_SETUP) + "perl /tmp/.l812_s1.pl; rm -f /tmp/.l812_s1.pl\n" + HASHSET(1, "cat /srv/lab/app.log; cat /srv/lab/cron.d/*"),
     [chk('입력 파일(로그·작업 파일)이 처음 상태 그대로이다', HASHCHK(1, "cat /srv/lab/app.log; cat /srv/lab/cron.d/*")),
      chk('되풀이되는 폭주와 정확히 같은 시각에 도는 작업의 파일 이름을 저장했다', PL('c1', T1_CHECK) + "perl /tmp/.l812_c1.pl; r=$?; rm -f /tmp/.l812_c1.pl; exit $r")])

# 2
T2_SOL = r'''cat > /srv/lab/blame.sh <<'EOF'
#!/bin/bash
# usage: blame.sh deploy.log app.log
awk 'NR==FNR { if (($3=="deploy" && $5=="ok") || $3=="rollback") { n++; ct[n]=$1" "$2; cv[n]=$4 } next }
{ ts=$1" "$2; while (i<n && ct[i+1]<=ts) i++; if (i==0) next; tot[cv[i]]++; if ($3=="ERROR") err[cv[i]]++ }
END { for (v in tot) { r=err[v]/tot[v]; if (r>best) { best=r; bv=v } } print bv }' "$1" "$2"
EOF
bash /srv/lab/blame.sh /srv/lab/deploy.log /srv/lab/app.log

# 배포 줄에서 "ok" 배포와 롤백만 버전이 바뀐 시각으로 읽고(실패한 배포는 건너뜀), 앱 로그 줄마다 그 시각에 살아 있던 버전을 붙여 줄 수와 ERROR 수를 센다. 같은 버전이 두 구간이면 합쳐지고, 첫 배포 전 줄은 버전이 없어 건너뛴다. 건수가 아니라 ERROR/전체 비율이 가장 큰 버전을 낸다'''
T2_GENW = PL('g2', T2_GEN)
b.nt('릴리스를 올렸다 되돌렸다 했다: 에러 비율이 가장 높았던 버전',
     '`/srv/lab/deploy.log` 에는 배포·롤백 기록이, `/srv/lab/app.log` 에는 같은 날의 앱 로그가 있습니다. 어느 버전이 나빴는지 가리려고 합니다.\n\n`bash /srv/lab/blame.sh 배포로그 앱로그` 가 **에러 비율(ERROR 줄 수 ÷ 그 버전이 살아 있던 동안의 전체 줄 수)이 가장 높은 버전 이름 하나**만 출력하도록 `/srv/lab/blame.sh` 를 만드세요.\n\n- `deploy 버전 ok` 와 `rollback 버전` 은 그 시각부터 그 버전이 서비스 중이 됩니다. `deploy 버전 failed` 는 실패라 서비스 버전이 그대로입니다.\n- 롤백으로 같은 버전이 두 번 서비스됐다면 두 구간을 합쳐서 셉니다.\n- 로그 시각이 배포 시각과 같거나 늦으면 새 버전 몫이고, 첫 배포보다 앞선 줄은 버전을 알 수 없어 뺍니다.\n- 레벨은 앱 로그 줄의 셋째 칸입니다. 메시지 안에 ERROR 라는 글자가 있어도 레벨이 아니면 ERROR 줄이 아닙니다.\n\n채점은 처음 보는 로그 여러 벌에 이 스크립트를 돌려 봅니다.',
     '두 파일을 한 번에 awk 에 넘기면 첫 파일에서 "버전이 바뀐 시각 목록" 을 만들고 둘째 파일에서 줄마다 그 목록을 따라가며 셀 수 있습니다. 날짜와 시각이 같은 형식이라 글자 그대로 비교해도 시간 순서가 맞습니다.',
     T2_SOL,
     LAB + "\n" + T2_GENW + "perl /tmp/.l812_g2.pl $(date +%s) /srv/lab >/dev/null; rm -f /tmp/.l812_g2.pl",
     [chk('샘플 로그에서 버전 이름 한 줄을 출력한다', r'''[ -f /srv/lab/blame.sh ] && o=$(timeout 10 bash /srv/lab/blame.sh /srv/lab/deploy.log /srv/lab/app.log 2>/dev/null) && [ "$(printf '%s\n' "$o" | wc -l)" -eq 1 ] && printf '%s\n' "$o" | grep -qE '^v[0-9]+\.[0-9]+\.[0-9]+$' '''),
      chk('처음 보는 로그 세 벌에서도 비율이 가장 높은 버전을 맞힌다', T2_GENW + r'''d=$(mktemp -d); r=0; s=$(date +%s)
for i in 0 11 23; do rm -f $d/*; e=$(perl /tmp/.l812_g2.pl $((s + i)) $d) || r=1; o=$(cd /tmp && timeout 10 bash /srv/lab/blame.sh $d/deploy.log $d/app.log 2>/dev/null); [ "$o" = "$e" ] && [ -n "$e" ] || r=1; done
rm -rf $d /tmp/.l812_g2.pl; exit $r''')])

# 3
T3_SOL = r'''cat > /srv/lab/at.sh <<'EOF'
#!/bin/bash
# usage: at.sh FILE 'YYYY-MM-DD HH:MM:SS'
t=$(date -u -d "$2" +%s)
while read -r line; do
  user=${line%% *}
  case "$user" in reboot|wtmp|"") continue ;; esac
  mapfile -t d < <(printf '%s\n' "$line" | grep -oE '(Mon|Tue|Wed|Thu|Fri|Sat|Sun) [A-Z][a-z]{2} +[0-9]{1,2} [0-9:]{8} [0-9]{4}')
  [ ${#d[@]} -ge 1 ] || continue
  s=$(date -u -d "${d[0]}" +%s)
  if [ ${#d[@]} -ge 2 ]; then e=$(date -u -d "${d[1]}" +%s); else e=99999999999; fi
  if [ "$s" -le "$t" ] && [ "$t" -lt "$e" ]; then echo "$user"; fi
done < "$1" | sort -u
EOF
bash /srv/lab/at.sh /srv/lab/logins.txt '2026-11-26 03:30:00'

# 줄에서 시각 글자(요일 월 일 시각 연도)를 뽑으면 끝난 접속은 두 개, still logged in 은 하나다. date -d 로 같은 기준의 초 숫자로 바꿔 [시작, 끝) 에 들어오는지 본다. reboot·wtmp 줄은 건너뛴다'''
b.nt('사고 시각에 서버에 들어와 있던 계정이 누구인가: 자정을 넘긴 접속까지',
     '`/srv/lab/logins.txt` 는 `last -F` 가 낸 접속 기록을 저장한 파일입니다(최근 것이 위). 한 줄은 `계정 터미널 접속지 시작 시각 - 끝난 시각 (길이)` 모양이고, 아직 끝나지 않은 접속은 `still logged in` 입니다. 콘솔(`tty1`)로 들어온 줄은 접속지 칸이 비어 있고, `reboot` 줄과 맨 끝 `wtmp begins` 줄은 접속이 아닙니다.\n\n`bash /srv/lab/at.sh 기록파일 \'2026-11-26 03:30:00\'` 처럼 시각을 받아 **그 순간 접속해 있던 계정**을 중복 없이 이름순으로 한 줄에 하나씩 출력하는 `/srv/lab/at.sh` 를 만드세요.\n\n- 시작 시각 정각이면 접속 중이고, 끝난 시각 정각이면 이미 끝난 것으로 봅니다.\n- `still logged in` 은 시작한 뒤 계속 접속 중입니다.\n- 기록의 시각과 받은 시각은 모두 UTC 입니다.\n- 아무도 없으면 아무것도 출력하지 않습니다.\n\n채점은 처음 보는 기록 여러 벌과 여러 시각으로 돌려 봅니다.',
     '시각 글자를 date -d 로 epoch 초 숫자로 바꿔 비교하면 자정을 넘겨도 문제가 없습니다. 줄마다 시각 글자가 한 개 나오는 줄과 두 개 나오는 줄이 있다는 점을 이용해 보세요.',
     T3_SOL,
     LAB + "\n" + PL('g3', T3_GEN) + "perl /tmp/.l812_g3.pl $(date +%s) /srv/lab sample; rm -f /tmp/.l812_g3.pl",
     [chk('샘플 기록에서 계정 이름만 출력한다(reboot·wtmp 줄 제외)', r'''[ -f /srv/lab/at.sh ] && o=$(timeout 10 bash /srv/lab/at.sh /srv/lab/logins.txt '2026-12-30 00:00:00' 2>/dev/null) && [ -n "$o" ] && ! printf '%s\n' "$o" | grep -qvE '^[a-z]+$' && ! printf '%s\n' "$o" | grep -qE 'reboot|wtmp' '''),
      chk('처음 보는 기록 세 벌에서 여러 시각마다 접속 중이던 계정을 맞힌다', PL('g3', T3_GEN) + r'''d=$(mktemp -d); r=0; s=$(date +%s)
for i in 0 13 29; do rm -f $d/*; perl /tmp/.l812_g3.pl $((s + i)) $d || r=1
  while IFS="	" read -r t exp; do got=$(cd /tmp && timeout 10 bash /srv/lab/at.sh $d/logins.txt "$t" 2>/dev/null | tr '\n' ' ' | sed 's/ $//'); [ "$got" = "$exp" ] || r=1; done < $d/cases; done
rm -rf $d /tmp/.l812_g3.pl; exit $r''')])

# 4
T4_SOL = r'''cat > /srv/lab/resplit.sh <<'EOF'
#!/bin/bash
# usage: resplit.sh DIR
dir=${1%/}
tmp=$(mktemp)
cat "$dir"/app-*.log | awk '/^[0-9][0-9][0-9][0-9]-/ { d=$1 } { printf "%s\t%s\n", d, $0 }' | sort -s -t "$(printf '\t')" -k1,1 > "$tmp"
rm -f "$dir"/app-*.log
awk -F'\t' -v dir="$dir" '{ f=dir "/app-" $1 ".log"; sub(/^[^\t]*\t/, ""); print > f }' "$tmp"
rm -f "$tmp"
EOF
bash /srv/lab/resplit.sh /srv/lab/logs
ls /srv/lab/logs

# 날짜로 시작하는 줄에서 날짜를 기억해 두고(들여쓴 줄은 앞 기록의 날짜를 이어 받는다) 모든 줄 앞에 붙인 뒤, 날짜로만 안정 정렬(-s)하면 같은 날짜 안에서는 읽은 순서(파일 이름순)가 그대로다. 원래 파일을 지우고 날짜별 파일에 다시 쓴다'''
T4_REF = r'''
my $dir = shift; my @files = sort glob("$dir/app-*.log"); my (%g, $d);
for my $f (@files) { open my $h, '<', $f or exit 1; while (<$h>) { $d = $1 if /^(\d{4}-\d\d-\d\d) /; push @{$g{$d}}, $_ } }
my @names = sort map { "app-$_.log" } keys %g; opendir my $dh, $dir; my @have = sort grep { !/^\./ } readdir $dh;
exit 1 unless "@names" eq "@have";
for my $k (keys %g) { open my $h, '<', "$dir/app-$k.log" or exit 1; my @l = <$h>; exit 1 unless join('', @l) eq join('', @{$g{$k}}) }
exit 0;'''
b.nt('자정이 지나도 어제 날짜 파일에만 로그가 쌓였다: 날짜별 파일로 다시 나누기',
     '`/srv/lab/logs` 에는 `app-날짜.log` 파일이 있습니다. 이 앱은 **시작할 때의 날짜**로 파일 이름을 한 번 정하고 계속 같은 파일에 써서, 자정을 넘긴 줄도 앞 날짜 파일에 들어가 있습니다(중간에 앱을 다시 시작해 새 날짜 파일이 생긴 구간도 있습니다). 줄은 `YYYY-MM-DD HH:MM:SS 레벨 ...` 로 시작하고, ERROR 기록 밑에는 들여쓴 스택 줄이 따라옵니다. 들여쓴 줄은 바로 앞 기록의 일부입니다.\n\n`bash /srv/lab/resplit.sh 폴더` 가 그 폴더의 `app-*.log` 를 **줄의 날짜에 맞는 파일**로 다시 나누도록 `/srv/lab/resplit.sh` 를 만들고 `/srv/lab/logs` 에 실행하세요.\n\n- 각 파일에는 이름의 날짜에 해당하는 기록만 들어갑니다. 기록은 시각 순서로 이미 파일 이름순으로 이어져 있으니, 같은 날짜 안의 줄 순서는 원래 읽히던 순서 그대로입니다.\n- 줄을 잃거나 두 번 넣지 않습니다. 없던 날짜의 파일은 새로 만듭니다.\n- 같은 폴더에 다시 실행해도 결과가 같고, 폴더에 다른 파일을 남기지 않습니다.\n\n채점은 처음 보는 폴더에도 돌려 봅니다.',
     'awk 로 줄마다 "이 줄이 속한 날짜" 를 앞에 붙이면(들여쓴 줄은 직전 날짜를 물려받음) 나누기와 합치기가 쉬워집니다. 날짜로 정렬할 때는 sort -s 처럼 같은 키끼리 입력 순서를 지키는 방법을 쓰세요.',
     T4_SOL,
     LAB + "\n" + PL('g4', T4_GEN) + "perl /tmp/.l812_g4.pl $(date +%s) /srv/lab/logs; rm -rf /srv/lab/logs.expect /tmp/.l812_g4.pl\n" + HASHSET(4, "cat /srv/lab/logs/app-*.log | LC_ALL=C sort"),
     [chk('입력 줄이 처음 그대로이다(줄을 잃거나 바꾸지 않았다)', HASHCHK(4, "cat /srv/lab/logs/app-*.log | LC_ALL=C sort")),
      chk('/srv/lab/logs 가 날짜별 파일로 나뉘었다(스택 줄은 앞 기록을 따라간다)', PL('r4', T4_REF) + r'''perl /tmp/.l812_r4.pl /srv/lab/logs; r=$?; rm -f /tmp/.l812_r4.pl; exit $r'''),
      chk('처음 보는 폴더도 나누고, 다시 돌려도 같은 결과이다', PL('g4', T4_GEN) + r'''d=$(mktemp -d); r=0; s=$(date +%s)
for i in 0 5 9; do rm -rf $d/*; perl /tmp/.l812_g4.pl $((s + i)) $d/in || r=1
  (cd /tmp && timeout 10 bash /srv/lab/resplit.sh $d/in >/dev/null 2>&1); diff -r $d/in $d/in.expect >/dev/null 2>&1 || r=1
  (cd /tmp && timeout 10 bash /srv/lab/resplit.sh $d/in >/dev/null 2>&1); diff -r $d/in $d/in.expect >/dev/null 2>&1 || r=1; done
rm -rf $d /tmp/.l812_g4.pl; exit $r''')])

# 5
T5_SOL = r'''cat > /srv/lab/alarm.sh <<'EOF'
#!/bin/bash
# usage: alarm.sh LOGFILE N
awk -F'"' -v n="$2" '
{ split($3, s, " "); if (s[1] < 500 || s[1] > 599) next
  match($1, /:[0-9][0-9]:[0-9][0-9]:[0-9][0-9] /); m = substr($1, RSTART + 1, 5)
  if ($8 != "-") { split($8, x, ","); c = x[1] } else { split($1, a, " "); c = a[1] }
  if (!((m, c) in seen)) { seen[m, c] = 1; cnt[m]++ } }
END { for (m in cnt) if (cnt[m] >= n) print m }' "$1" | sort
EOF
bash /srv/lab/alarm.sh /srv/lab/access.log 5

# 따옴표로 칸을 나누면 셋째 칸이 상태 코드, 여덟째 칸이 X-Forwarded-For 다. 사용자는 그 칸의 첫 주소(없으면 첫 칸의 주소)이고, (분, 사용자) 쌍을 한 번만 세서 분마다 서로 다른 사용자 수를 구한다'''
T5_GENW = PL('g5', T5_GEN)
b.nt('프록시 뒤라 접속 주소가 전부 같아 보인다: 분당 서로 다른 실패 사용자 수로 알림 조건 만들기',
     '`/srv/lab/access.log` 는 로드밸런서 뒤 웹 서버의 접속 로그입니다. 줄 모양은 이렇습니다.\n\n`10.0.0.2 - - [26/Nov/2026:10:15:32 +0000] "GET /api/items HTTP/1.1" 502 173 "-" "curl/7.81.0" "198.51.100.7, 10.0.0.2"`\n\n맨 끝 따옴표 안은 `X-Forwarded-For` 입니다. 프록시를 거친 요청은 첫 칸이 프록시 주소(`10.0.0.2` 등)이고, **진짜 사용자는 `X-Forwarded-For` 의 첫 번째 주소**입니다. 그 값이 `-` 이면 프록시 없이 직접 온 요청이라 첫 칸이 사용자입니다.\n\n`bash /srv/lab/alarm.sh 로그 N` 이 **상태 코드 500~599 를 받은 서로 다른 사용자가 한 분 안에 N 명 이상**인 분을 `10:15` 모양(시:분)으로 시각 순서대로 한 줄에 하나씩 출력하도록 `/srv/lab/alarm.sh` 를 만드세요. 한 사용자가 같은 분에 여러 번 실패해도 한 명으로 셉니다.\n\n채점은 처음 보는 로그와 다른 N 으로 돌려 봅니다.',
     '"따옴표를 칸 나누는 글자" 로 쓰면 요청·상태·마지막 주소 칸을 번호로 집을 수 있습니다. (분, 사용자) 쌍을 이미 본 적 있는지 배열로 기억하면 분마다 서로 다른 사용자 수를 셀 수 있습니다.',
     T5_SOL,
     LAB + "\n" + T5_GENW + "perl /tmp/.l812_g5.pl $(date +%s) /srv/lab/access.log 5 >/dev/null; rm -f /tmp/.l812_g5.pl",
     [chk('샘플 로그에서 시:분 모양의 줄을 출력한다', r'''[ -f /srv/lab/alarm.sh ] && o=$(timeout 10 bash /srv/lab/alarm.sh /srv/lab/access.log 5 2>/dev/null) && [ -n "$o" ] && ! printf '%s\n' "$o" | grep -qvE '^[0-9]{2}:[0-9]{2}$' '''),
      chk('처음 보는 로그 여러 벌과 다른 N 에서 알림 분을 맞힌다', T5_GENW + r'''d=$(mktemp -d); r=0; s=$(date +%s)
for i in 0 3 8; do for N in 5 3; do perl /tmp/.l812_g5.pl $((s + i)) $d/a.log $N > $d/exp || r=1; (cd /tmp && timeout 10 bash /srv/lab/alarm.sh $d/a.log $N > $d/got 2>/dev/null); cmp -s $d/exp $d/got && [ -s $d/exp ] || r=1; done; done
rm -rf $d /tmp/.l812_g5.pl; exit $r''')])

# 6
T6_FIND = r'''awk '/kernel: \[ *0.000000\] Linux version/ { if (n && !clean) print $1,$2,$3; n++; clean=0 } /systemd\[1\]: Shutting down\.$/ { clean=1 }' /srv/lab/messages'''
b.nt('서버가 저절로 다시 켜졌다는 제보: 로그에서 비정상 종료 뒤에 시작한 부팅 찾기',
     '`/srv/lab/messages` 는 syslog 한 파일에 여러 번의 부팅 기록이 이어진 것입니다(연도는 없습니다). 부팅이 시작될 때마다 커널이 `Linux version ...` 줄을 남기고, 그 줄이 그 부팅의 첫 줄입니다. 정상적으로 끄거나 재부팅했다면 그 부팅의 끝에 systemd 가 `systemd[1]: Shutting down.` 줄을 남깁니다. 그 줄 없이 다음 부팅이 시작됐다면 전원이 나갔거나 서버가 멈춰서 강제로 껐다는 뜻입니다.\n\n**비정상 종료 뒤에 시작한 부팅**의 시작 시각을 `Nov 14 02:31:07` 모양 그대로(월 일 시:분:초) 파일에 나온 순서대로 한 줄에 하나씩 `/tmp/unclean.txt` 에 저장하세요. 첫 부팅 앞에서 무슨 일이 있었는지는 알 수 없으니 넣지 않습니다.',
     'awk 변수 하나를 깃발로 써서, 부팅 첫 줄을 만날 때마다 앞 부팅에서 정상 종료 줄을 봤는지 확인하고 깃발을 지우는 방식이면 됩니다. 비슷한 낱말이 든 다른 프로그램의 줄에 속지 않도록 줄 전체의 모양을 확인하세요.',
     T6_FIND + " > /tmp/unclean.txt\ncat /tmp/unclean.txt\n\n# 부팅 첫 줄을 만나면 직전 부팅에서 clean 표시가 없었을 때만 이 줄의 시각을 기록하고 표시를 지운다. 정상 종료 줄은 'systemd[1]: Shutting down.' 이고, 다른 프로그램이 찍은 비슷한 낱말(소문자 shutting down worker, watchdog 의 같은 문장)은 정상 종료가 아니다",
     LAB + "\n" + PL('s6', T6_SETUP) + "perl /tmp/.l812_s6.pl; rm -f /tmp/.l812_s6.pl\n" + HASHSET(6, "cat /srv/lab/messages"),
     [chk('입력 로그가 처음 상태 그대로이다', HASHCHK(6, "cat /srv/lab/messages")),
      chk('비정상 종료 뒤에 시작한 부팅의 시각을 순서대로 저장했다', PL('c6', T6_CHECK) + "perl /tmp/.l812_c6.pl; r=$?; rm -f /tmp/.l812_c6.pl; exit $r")])

# 7
T7_SOL = r'''cat > /srv/lab/peak.sh <<'EOF'
#!/bin/bash
# usage: peak.sh LOGFILE
LC_ALL=C sort -k1,1 -k2,2 -k3,3 "$1" | awk '$3=="START" { run[$4]=1; c++; if (c>m) { m=c; t=$2 } } $3=="END" && ($4 in run) { delete run[$4]; c-- } END { print m, t }'
EOF
bash /srv/lab/peak.sh /srv/lab/req.log

# 같은 시각이면 END 가 START 보다 먼저 오도록 (날짜, 시각, 종류) 로 정렬(알파벳 순으로 END < START)한 뒤, START 에서 +1, 짝이 있는 END 에서 -1 하며 최대값과 처음 닿은 시각을 적는다. START 없이 나온 END 는 run 에 없어서 건너뛴다'''
T7_GENW = PL('g7', T7_GEN)
b.nt('연결 풀이 끝내 바닥났다: 동시에 처리 중이던 요청의 최대 수와 그 시각',
     '`/srv/lab/req.log` 는 요청마다 시작과 끝 줄을 남기는 로그입니다. 줄 모양은 `2026-11-26 10:00:45.500 START req=r1042` 이고 끝 줄은 `END` 입니다. 줄은 시각 순으로 쌓였지만, **같은 밀리초에 찍힌 줄끼리는 순서가 섞여** 있습니다.\n\n`bash /srv/lab/peak.sh 로그` 가 **동시에 처리 중이던 요청 수의 최댓값**과 **그 수에 처음 닿은 시각**(시:분:초.밀리초)을 `최댓값 시각` 한 줄로 출력하도록 `/srv/lab/peak.sh` 를 만드세요. 예: `37 10:00:45.500`\n\n- 한 요청의 END 와 다른 요청의 START 가 같은 시각이면 두 요청은 겹치지 않은 것으로 봅니다.\n- END 가 없는 요청은 로그 끝까지 처리 중이었다고 봅니다.\n- START 없이 END 만 있는 줄은 무시합니다.\n\n채점은 처음 보는 로그 여러 벌에 돌려 봅니다.',
     '시각 순서로 줄을 놓은 뒤 START 에서 하나 올리고 END 에서 하나 내리면 지금 처리 중인 수가 나옵니다. 같은 시각의 줄을 어떤 순서로 놓을지가 결과를 좌우하니, 정렬 키를 시각 다음에 이벤트 종류로 잡는 것을 생각해 보세요.',
     T7_SOL,
     LAB + "\n" + T7_GENW + "perl /tmp/.l812_g7.pl $(date +%s) /srv/lab/req.log >/dev/null; rm -f /tmp/.l812_g7.pl",
     [chk('샘플 로그에서 최댓값과 시각 한 줄을 출력한다', r'''[ -f /srv/lab/peak.sh ] && o=$(timeout 10 bash /srv/lab/peak.sh /srv/lab/req.log 2>/dev/null) && printf '%s\n' "$o" | grep -qE '^[0-9]+ [0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}$' '''),
      chk('처음 보는 로그 여러 벌에서 최댓값과 처음 닿은 시각을 맞힌다', T7_GENW + r'''d=$(mktemp -d); r=0; s=$(date +%s)
for i in 0 4 17 31; do perl /tmp/.l812_g7.pl $((s + i)) $d/r.log > $d/exp || r=1; (cd /tmp && timeout 10 bash /srv/lab/peak.sh $d/r.log > $d/got 2>/dev/null); cmp -s $d/exp $d/got || r=1; done
rm -rf $d /tmp/.l812_g7.pl; exit $r''')])

# 8
b.choice('copytruncate 로 회전한 로그에서 사라질 수 있는 것', '로그 회전 설정에 `copytruncate` 를 넣었습니다. 이 방식에서 일어날 수 있는 일로 맞는 것은?', '복사하는 일과 원본을 비우는 일은 한 순간이 아니라는 점을 생각해 보세요.',
         ['복사한 뒤 비우기 전에 쓰인 줄은 어느 파일에도 없을 수 있다', '프로세스가 새 파일을 열도록 반드시 신호를 보내 재시작시킨다', '이름만 바꿔 보관하므로 프로세스가 곧바로 새 파일에 쓰게 된다', '회전 뒤 프로세스가 지운 파일에 계속 쓰게 되어 공간이 안 줄어든다'], 0,
         'copytruncate 는 원본을 다른 이름으로 복사한 다음 원본 파일을 0 바이트로 비우는 방식이라 프로세스가 파일을 다시 열 필요가 없습니다. 대신 복사가 끝난 뒤 비우기 전까지의 짧은 사이에 쓰인 줄은 복사본에도 비워진 원본에도 남지 않아 사라질 수 있습니다. 반대로 create 방식은 이름을 바꾸고 새 파일을 만드는데, 프로세스에 다시 열라는 신호를 안 보내면 프로세스는 옛 파일(이름이 바뀌었거나 지워진 파일)에 계속 씁니다.')
# 9
b.fill('분 단위로 묶어 세기', '로그 줄이 `2026-11-26 10:15:32 INFO ...` 처럼 시각으로 시작하고 시간 순서대로 쌓여 있습니다. **분 단위**로 몇 줄씩 찍혔는지 보려고 합니다. 빈칸을 채우세요.', '분까지의 글자 수를 세어 보세요. 날짜와 시각 사이의 공백과 콜론도 글자입니다.',
       "cut -c1-{0} app.log | uniq -c", ['16', '13', '10', '19', '5'], [0],
       '`2026-11-26 10:15` 는 연 4 + 하이픈 1 + 월 2 + 하이픈 1 + 일 2 + 공백 1 + 시 2 + 콜론 1 + 분 2 = 16글자입니다. 앞 16글자만 남기고 uniq -c 로 같은 값이 이어진 줄 수를 세면 분별 줄 수가 됩니다(uniq 는 이웃한 줄만 비교하므로 시간 순서대로 쌓인 로그여야 합니다). 13 은 시(時) 단위, 10 은 날짜 단위, 19 는 초 단위입니다.')
# 10
b.order('두 서비스 로그에서 장애가 먼저 시작된 쪽 찾기', '서비스 A 의 로그는 UTC 로, 서비스 B 의 로그는 서울 시각으로 시각이 적혀 있습니다. 두 로그에서 어느 쪽이 먼저 오류를 냈는지 가리려고 합니다. 각 단계는 바로 앞 단계가 끝나야 할 수 있도록 순서를 놓으세요.', '표기와 시간대를 알아야 합칠 수 있습니다.',
        ['합친 목록에서 가장 먼저 나오는 오류 줄과 그 직전 줄들을 읽는다', '줄 앞에 같은 기준으로 바꾼 시각을 붙인다', '두 로그의 시각 표기와 시간대가 같은지 먼저 확인한다', '같은 기준이 된 두 로그를 하나로 합쳐 시각 순으로 정렬한다'], [2, 1, 3, 0],
        '표기와 시간대가 다르면 글자를 그대로 비교할 수 없으므로 먼저 둘이 같은지 확인하고, 다르면 모든 줄에 같은 기준(예: UTC)의 시각을 붙입니다. 그렇게 기준이 같아진 뒤에야 두 로그를 합쳐 정렬할 수 있고, 합친 목록에서 첫 오류와 그 직전 줄들을 읽어야 어느 쪽이 먼저인지와 원인 후보가 보입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# ERROR 가 많은 분을 본다. 시각은 둘째 칸이고, 앞 다섯 글자가 시:분이다
grep ' ERROR ' /srv/lab/app.log | awk '{print substr($2, 1, 5)}' | sort | uniq -c | sort -rn | head -n 30

# 작업들이 도는 시각을 본다
grep -v '^#' /srv/lab/cron.d/*

''' + EX + '''# 시마다 되풀이되는 분이 6, 21, 36, 51 이면 6분에 시작해 15분 간격이다. 매시 그 분들에 도는 작업은 6-59/15 다
echo stats-rollup > /tmp/culprit.txt

# */15 는 0, 15, 30, 45 분이라 시작이 다르다. 분이 같아도 시 칸이 숫자면 하루에 한 시간만 돈다''',
    6: '''# 부팅 첫 줄과 정상 종료 줄만 뽑아 순서대로 본다
grep -E 'Linux version|systemd\\[1\\]: Shutting down\\.' /srv/lab/messages | cut -c1-80

''' + EX + '''# Shutting down 없이 Linux version 이 이어서 나온 곳이 비정상 종료다. 뒤에 나온 부팅의 시각을 적는다
cat > /tmp/unclean.txt <<'EOF'
Nov 15 06:11:12
Nov 15 12:07:38
EOF

# watchdog 같은 다른 프로그램도 Shutting down 이라고 적는다. systemd[1] 이 적은 줄만 정상 종료의 증거다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/blame.sh', runs=['bash /srv/lab/blame.sh /srv/lab/deploy.log /srv/lab/app.log'], code=r'''
#!/bin/bash
# usage: blame.sh deploy.log app.log
awk '
NR == FNR {                         # 첫 파일(배포 기록): 버전이 바뀐 시각을 순서대로 적는다
  #[ 버전이 정말 바뀐 줄이면 n 을 하나 늘리고 when[n] 에 시각($1 " " $2), ver[n] 에 버전($4)을 적는다
  #> 바뀐 줄은 rollback 이거나, deploy 이면서 결과($5)가 ok 인 줄이다. failed 는 버전이 그대로다
  if ($3 == "rollback" || ($3 == "deploy" && $5 == "ok")) { n++; when[n] = $1 " " $2; ver[n] = $4 }
  #]
  next
}
{                                   # 둘째 파일(앱 로그)
  while (i < n && when[i + 1] <= $1 " " $2) i++   # 이 줄의 시각에 살아 있던 버전까지 넘어간다
  if (i == 0) next                                # 첫 배포보다 앞선 줄
  #[ 버전 ver[i] 의 줄 수 total 을 하나 늘리고, 레벨($3)이 ERROR 면 err 도 늘린다
  #> 버전 이름으로 세므로 롤백으로 두 번 서비스된 버전도 저절로 합쳐진다
  total[ver[i]]++
  if ($3 == "ERROR") err[ver[i]]++
  #]
}
END {
  for (v in total) { r = err[v] / total[v]; if (r > best) { best = r; bad = v } }
  print bad
}' "$1" "$2"
'''),
    3: dict(file='/srv/lab/at.sh', runs=["bash /srv/lab/at.sh /srv/lab/logins.txt '2026-11-26 03:30:00'"], code=r'''
#!/bin/bash
# usage: at.sh FILE 'YYYY-MM-DD HH:MM:SS'
#[ 받은 시각($2)을 epoch 초로 바꿔 t 에 담는다 (date -u -d "시각" +%s)
#> 숫자로 바꾸면 자정을 넘긴 접속도 크기 비교만으로 가릴 수 있다
#| t=0
t=$(date -u -d "$2" +%s)
#]
while read -r line; do
  user=${line%% *}
  case "$user" in reboot|wtmp|"") continue ;; esac
  # 줄에서 "Thu Nov 26 03:10:00 2026" 모양의 시각을 모두 뽑는다: d[0] 시작, d[1] 끝(없을 수도 있다)
  mapfile -t d < <(grep -oE '(Mon|Tue|Wed|Thu|Fri|Sat|Sun) [A-Z][a-z]{2} +[0-9]+ [0-9:]{8} [0-9]{4}' <<< "$line")
  [ ${#d[@]} -ge 1 ] || continue
  start=$(date -u -d "${d[0]}" +%s)
  end=99999999999                       # still logged in 이면 끝이 없다
  [ ${#d[@]} -ge 2 ] && end=$(date -u -d "${d[1]}" +%s)
  #[ start 이상이고 end 미만인 때에 t 가 들면 echo "$user" 한다 (-le, -lt)
  #> 시작 정각은 접속 중이고 끝난 정각은 아니므로 한쪽만 등호를 넣는다
  if [ "$start" -le "$t" ] && [ "$t" -lt "$end" ]; then echo "$user"; fi
  #]
done < "$1" | sort -u
'''),
    4: dict(file='/srv/lab/resplit.sh', runs=['bash /srv/lab/resplit.sh /srv/lab/logs', 'ls /srv/lab/logs'], end='새 파일을 다 만들고 줄 수를 견준 뒤에 원본과 바꾸므로 중간에 실패해도 로그를 잃지 않고, 두 번 실행해도 결과가 같다. 앱 쪽에서는 자정마다 파일을 다시 열게 하거나 logrotate 에 맡기는 것이 근본 해결이다', code=r'''
#!/bin/bash
# usage: resplit.sh DIR
dir=${1%/}
tmp=$(mktemp)
new=$(mktemp -d)                   # 새 파일은 여기에 먼저 만든다
# 1) 모든 줄 앞에 "날짜<탭>" 을 붙인다
cat "$dir"/app-*.log | awk '
#[ 날짜로 시작하는 줄(/^[0-9][0-9][0-9][0-9]-/)이면 d 에 날짜($1)를 기억한다
#> 들여쓴 스택 줄에는 날짜가 없으니, 바로 앞 기록의 날짜를 d 에 들고 있다가 그대로 쓴다
/^[0-9][0-9][0-9][0-9]-/ { d = $1 }
#]
{ print d "\t" $0 }' > "$tmp"
# 2) 붙여 둔 날짜를 떼고 그 날짜의 파일에 쓴다
awk -F'\t' -v new="$new" '{
  day = $1
  sub(/^[^\t]*\t/, "")
  #[ 이 줄을 new "/app-" day ".log" 파일에 쓴다. awk 는 print > 파일이름 으로 여러 파일에 나눠 쓸 수 있다
  #> 읽은 순서 그대로 쓰므로 같은 날짜 안의 줄 순서가 바뀌지 않는다
  file = new "/app-" day ".log"
  print > file
  #]
}' "$tmp"
# 3) 잃은 줄이 없을 때만 원본과 바꾼다. 덜 채운 채 실행해도 원본은 그대로 남는다
if [ ! -e "$new/app-.log" ] && [ "$(cat "$new"/* 2>/dev/null | wc -l)" = "$(cat "$dir"/app-*.log | wc -l)" ]; then
  rm -f "$dir"/app-*.log
  mv "$new"/* "$dir"/ || exit 1    # 옮기지 못했으면 새 파일을 지우지 않고 멈춘다
else
  echo "줄 수가 맞지 않아 원본을 바꾸지 않았다" >&2
fi
rm -rf "$tmp" "$new"
'''),
    7: dict(file='/srv/lab/peak.sh', runs=['bash /srv/lab/peak.sh /srv/lab/req.log'], end='이렇게 구한 최댓값을 연결 풀 크기와 견주면 풀이 정말 모자랐는지 알 수 있다', code=r'''
#!/bin/bash
# usage: peak.sh LOGFILE
#[ 날짜, 시각, START/END 순서로 정렬한 결과를 awk 로 넘긴다 (sort -k1,1 -k2,2 -k3,3)
#> 알파벳 순으로 END 가 START 보다 앞이라, 같은 시각이면 끝난 요청을 먼저 빼게 된다
#| cat "$1" | awk '
LC_ALL=C sort -k1,1 -k2,2 -k3,3 "$1" | awk '
#]
$3 == "START" {
  run[$4] = 1
  now++
  #[ 지금 수(now)가 지금까지의 최댓값(max)보다 크면 max 와 그 시각 at 을 바꾼다
  #> 클 때만 바꾸면 그 수에 처음 닿은 시각이 남는다
  if (now > max) { max = now; at = $2 }
  #]
}
$3 == "END" && ($4 in run) { delete run[$4]; now-- }     # START 없는 END 는 무시한다
END { print max, at }'
'''),
})

if __name__ == '__main__':
    preview(b)
