import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1357: OpenStack 단원 41(오브젝트와 자동화) 쉬운 실습 — Heat 심화(392) 퀴즈 바로 뒤에 둔다(364 Heat 기초도 앞에 있다). 실습 5개 + 퀴즈 2개(생성기가 형식 3종을 요구).
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니",
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 364·392 에서 배운 HOT 구조·파라미터 제약·hidden·내장 함수·삭제 정책·환경 파일을
#   깨진 템플릿을 고치며 손으로 써 본다.
# 비교한 세트(분야 OpenStack 실습 제목 전체 + new_sets·migrations·02 스냅숏을 영어·한국어로 grep, 2026-12-16): Heat 를 다루는 것은 364·392(퀴즈) 뿐이다.
#   heat_template_version·get_resource·resource_registry·deletion_policy·hidden: true 는 두 퀴즈 글에만 있고, allowed_values·parameter_defaults·
#   OS::Neutron::Port·fixed_ips 는 어디에도 없다. 단원 41 의 실습(1067·1089·1121·1136·1257)은 openstack CLI·SDK 자동화라 겹치지 않는다.
#   1257 의 clouds.yaml/secure.yaml 나누기는 클라이언트 설정 파일이고, 여기 5번은 Heat 환경 파일(env.yaml)이다.
# 샌드박스 linux(etude-linux: ubuntu 22.04, sh=dash, vim·sed·awk·perl). Heat 가 없어(spec_openstack_lab.md 범위 밖, 1257 헤더와 같은 결정)
#   템플릿을 스택으로 만들어 보지 못한다. 그래서 "Heat 가 받아들인다" 가 아니라 "HOT 명세가 요구하는 구조를 갖췄다" 를 채점하고 글에서도 그렇게 말한다.
# 채점 설계: YAML 파서(python3-yaml)가 없어 perl 로 쓴 작은 YAML 읽개(FLAT)가 파일을 "경로 → 값" 으로 펴고, 경로와 값을 비교한다.
#   블록 맵·목록(들여 쓰지 않은 목록 포함), 흐름 [] {}(여러 줄 포함), 작은·큰따옴표, 블록 문자열(| >), 주석, ---, CRLF 를 읽는다.
#   탭 들여쓰기·앵커·별칭·태그·중복 키·들여쓰기 어긋남은 오류로 본다(문제 글에 적음). 그래서 같은 내용을 블록이든 흐름이든, 따옴표가 있든 없든
#   같은 경로·값으로 펴져 통과한다. "그대로 둔다" 는 기준 템플릿을 같은 읽개로 편 것과 고칠 곳만 빼고 같은지로 본다(형식이 아니라 내용 비교).
#   손으로 시험한 변형은 이 세트를 만든 세션 보고에 있다. 숫자는 10 과 10.0 을 같게, 버전은 2018-08-31·rocky, 삭제 정책은 HOT 명세대로
#   대·소문자 첫 글자(2016-10-14 이후 소문자 허용), resource_registry 의 파일은 이름·./이름·file:// 절대 경로를 받는다.
# HOT 명세와 대조(openstack/heat master, 2026-12-16): hot_spec.rst 의 "2018-08-31 | rocky", range 의 경계 포함·min/max, allowed_values 의 흐름/블록 두 쓰기,
#   hidden, deletion_policy(Delete·Retain·Snapshot, 리소스 속성 수준), environment_format.py 의 SECTIONS(parameters·resource_registry·parameter_defaults·
#   encrypted_param_names·event_sinks·parameter_merge_strategies)와 "wrong section"·"empty section" 거부, properties.py 의 "Unknown Property",
#   OS::Neutron::Port 의 fixed_ips 속성.
# 기대값·기준 템플릿은 /var/tmp/.lab_* (위협 모델 안). 이름 앞머리·flavor 목록·범위·삭제 정책·환경 값은 setup 마다 바뀐다.


def gz64(text):
    """채점·생성 perl 을 gzip 으로 줄여 base64 로 싣는다 (체크마다 같은 읽개가 들어가 길어지므로)."""
    import gzip
    return base64.b64encode(gzip.compress(text.encode(), mtime=0)).decode()


FLAT = r'''# YAML 일부(블록 맵·목록, 흐름 [] {}, 따옴표, 블록 문자열 | >, 주석)를 읽어 "경로<TAB>값" 줄로 편다. 앵커·태그·탭 들여쓰기는 오류.
our (@L, $i, %seen, %F);
sub fail { die "yaml: $_[0] (line " . ($i + 1) . ")\n" }
sub out { my ($p, $v) = @_; $F{$p eq '' ? '/' : $p} = $v }
sub strip { my $s = shift; my ($q, $r) = ('', '');
  for (my $k = 0; $k < length $s; $k++) { my $c = substr($s, $k, 1);
    if ($q) { $r .= $c;
      if ($q eq '"' && $c eq '\\') { $r .= substr($s, $k + 1, 1); $k++; next }
      if ($c eq $q) { if ($q eq "'" && substr($s, $k + 1, 1) eq "'") { $r .= "'"; $k++; next } $q = '' }
      next }
    last if $c eq '#' && ($k == 0 || substr($s, $k - 1, 1) =~ /\s/);
    $q = $c if ($c eq '"' || $c eq "'") && $r =~ /(^|[\s\[\{,:-])$/;
    $r .= $c }
  fail('unterminated quote') if $q;
  $r =~ s/\s+$//; $r }
sub peek { while ($i < @L) { my $l = $L[$i];
    fail('tab indent') if $l =~ /^ *\t/;
    my $c = strip($l);
    if ($c =~ /^\s*$/ || $c =~ /^(---|\.\.\.)$/) { $i++; next }
    fail('anchor/alias/tag not supported') if $c =~ /(^|[\s\[\{,:-])[&*!]\S/;
    $c =~ /^( *)(.*)$/; return (length $1, $2) }
  (-1, undef) }
sub unq { my $s = shift;
  if ($s =~ /^'(.*)'$/s) { my $v = $1; $v =~ s/''/'/g; return $v }
  if ($s =~ /^"(.*)"$/s) { my $v = $1; $v =~ s/\\(.)/$1 eq 'n' ? "\n" : $1 eq 't' ? "\t" : $1/ge; return $v }
  return '~' if $s eq '' || $s eq '~' || $s eq 'null' || $s eq 'Null' || $s eq 'NULL';
  fail("bad plain scalar '$s'") if $s =~ /^[\[\]{}]|: |:$/ || $s =~ /^- /;
  $s }
sub key_split { my $c = shift;
  return ($1 =~ s/''/'/gr, $2) if $c =~ /^'((?:[^']|'')*)'\s*:(?:\s+(.*))?$/;
  return ($1, $2) if $c =~ /^"([^"]*)"\s*:(?:\s+(.*))?$/;
  return ($1, $2) if $c =~ /^((?:[^\s'"\[\]{},#&*!|>:-]|-(?=\S)|:(?=\S))(?:[^:]|:(?=\S))*?)\s*:(?:\s+(.*))?$/;
  () }
sub is_key { my @k = key_split(shift); scalar @k }
sub kp { my ($p, $k) = @_; fail("dup key $p/$k") if $seen{"$p/$k"}++; "$p/$k" }

# 흐름 형식
sub fws { my $r = shift; $$r =~ s/^\s+//; }
sub flow { my ($r, $p) = @_; fws($r);
  if ($$r =~ s/^\[//) { my $n = 0;
    while (1) { fws($r); if ($$r =~ s/^\]//) { last }
      flow($r, "$p/$n"); $n++; fws($r);
      next if $$r =~ s/^,//; if ($$r =~ s/^\]//) { last } fail('bad flow seq') }
    out($p, '[seq]'); return }
  if ($$r =~ s/^\{//) {
    while (1) { fws($r); last if $$r =~ s/^\}//;
      my $k;
      if ($$r =~ s/^'((?:[^']|'')*)'//) { $k = $1 =~ s/''/'/gr } elsif ($$r =~ s/^"([^"]*)"//) { $k = $1 }
      elsif ($$r =~ s/^((?:[^\s:,\[\]{}'"]|:(?![\s,\[\]{}]))(?:[^:,\[\]{}]|:(?![\s,\[\]{}]))*?)\s*(?=:(?:[\s,\[\]{}]|$))//) { $k = $1 } else { fail('bad flow key') }
      fws($r); $$r =~ s/^:// or fail('missing : in flow map'); fws($r);
      my $kk = kp($p, $k);
      if ($$r =~ /^[,}]/) { out($kk, '~') } else { flow($r, $kk) }
      fws($r); next if $$r =~ s/^,//; last if $$r =~ s/^\}//; fail('bad flow map') }
    out($p, '{map}'); return }
  if ($$r =~ s/^('(?:[^']|'')*'|"(?:[^"\\]|\\.)*")//) { out($p, unq($1)); return }
  if ($$r =~ s/^([^,\[\]{}]+)//) { my $v = $1; $v =~ s/\s+$//; out($p, unq($v)); return }
  fail('bad flow value') }
sub flow_text { my ($first, $ind) = @_; my $t = $first;
  my $bal = sub { my $s = shift; $s =~ s/'(?:[^']|'')*'|"(?:[^"\\]|\\.)*"//g; (() = $s =~ /[\[\{]/g) - (() = $s =~ /[\]\}]/g) };
  while ($bal->($t) > 0) { fail('unclosed flow') if $i >= @L; my $c = strip($L[$i]); $i++; $t .= ' ' . $c }
  $t }

sub value { my ($p, $rest, $ind, $inmap) = @_;
  if (!defined $rest || $rest eq '') {
    my ($n, $c) = peek();
    if ($n > $ind) { node($p, $n) }
    elsif ($inmap && $n == $ind && $c =~ /^-( |$)/) { seq($p, $n) }
    else { out($p, '~') }
    return }
  if ($rest =~ /^[|>][-+]?$/) { my $fold = $rest =~ /^>/; my @b; my $bi;
    while ($i < @L) { my $l = $L[$i];
      if ($l =~ /^\s*$/) { push @b, ''; $i++; next }
      $l =~ /^( *)/; my $n = length $1; last if $n <= $ind;
      $bi //= $n; last if $n < $bi; push @b, substr($l, $bi); $i++ }
    pop @b while @b && $b[-1] eq '';
    out($p, join($fold ? ' ' : '\n', @b)); return }
  if ($rest =~ /^[\[\{]/) { my $t = flow_text($rest, $ind); flow(\$t, $p); fws(\$t); fail('junk after flow') if $t ne ''; return }
  out($p, unq($rest)) }

sub node { my ($p, $ind) = @_; my ($n, $c) = peek();
  if ($c =~ /^-( |$)/) { seq($p, $ind) } elsif (is_key($c)) { map_($p, $ind) }
  elsif ($c =~ /^[\[\{]/) { $i++; value($p, $c, $ind - 1, 0) }
  else { fail('unexpected line') } }

sub map_ { my ($p, $ind) = @_;
  while (1) { my ($n, $c) = peek(); last if $n < $ind; fail('bad indent') if $n > $ind;
    last if $c =~ /^-( |$)/ && $p ne '';
    my ($k, $rest) = key_split($c); fail('expected key') unless defined $k;
    $i++; value(kp($p, $k), $rest, $ind, 1) }
  out($p, '{map}') }

sub seq { my ($p, $ind) = @_; my $n0 = 0;
  while (1) { my ($n, $c) = peek(); last if $n != $ind || $c !~ /^-( +(.*))?$/;
    my $rest = defined $2 ? $2 : ''; my $q = "$p/$n0"; $n0++;
    my $col = $ind + length($c) - length($rest);
    if ($rest ne '' && ($rest =~ /^-( |$)/ || ($rest !~ /^[\[\{'"]/ || $rest =~ /^['"][^'"]*['"]\s*:/) && is_key($rest))) {
      $L[$i] = (' ' x $col) . $rest; node($q, $col) }
    else { $i++; value($q, $rest, $ind, 0) } }
  out($p, '[seq]') }

sub flat { my $t = shift; @L = map { s/\r\z//r } split /\n/, $t, -1; $i = 0; %seen = (); %F = ();
  my ($n, $c) = peek(); fail('empty document') if $n < 0; fail('top level must start at column 0') if $n != 0;
  node('', 0); ($n) = peek(); fail('trailing content') if $n >= 0; return {%F} }
'''

LIB = r'''use strict; use warnings;
sub rnd { my $n = shift; open my $f, '<', '/dev/urandom' or die; read $f, my $b, 4; close $f; unpack('N', $b) % $n }
sub pick { $_[rnd(scalar @_)] }
sub wfile { my ($p, $t) = @_; open my $f, '>', $p or die "$p: $!"; print $f $t; close $f }
sub rfile { my $p = shift; open my $f, '<', $p or return undef; local $/; my $t = <$f>; close $f; $t }
'''

# 템플릿 만들기. 문제마다 그 문제가 고칠 곳만 깨 두고 나머지는 다 고친 모양이다. 기준(ref)은 그 문제를 바르게 고친 모양.
GEN = r'''
my $q = shift @ARGV; my $D = '/srv/lab/heat';
system('rm', '-rf', $D); system('mkdir', '-p', $D) == 0 or die;
my $N = pick('wiki', 'chat', 'blog', 'docs', 'board');
my @pool = ('m1.small', 'm1.medium', 'm1.large', 'c1.medium', 'c1.large', 'r1.large'); my @fl;
while (@fl < 3) { my $f = pick(@pool); push @fl, $f unless grep { $_ eq $f } @fl }
my ($mn, $mx) = (pick(10, 20, 40), pick(200, 300, 500, 1000)); my $def = pick(80, 100, 150);
my $pol = pick('Retain', 'Snapshot'); my $pw = 'changeme' . rnd(10000);
my $T = 'Lab::' . ucfirst($N) . '::Server'; my $TF = "${N}_server.yaml";
my ($efl, $esz) = (pick(@fl), $mn + 10 * (1 + rnd(15)));
sub tmpl { my %o = @_; my $t = '';
  $t .= 'heat_template_version: ' . ($o{badver} ? '2018-31-08' : '2018-08-31') . "\n\ndescription: 사내 $N 서버 한 대와 데이터 볼륨\n\nparameters:\n";
  $t .= "  flavor:\n    type: string\n    description: 서버 크기\n"; $t .= "    default: $fl[0]\n" unless $o{nodef};
  $t .= "    constraints:\n      - allowed_values: [" . join(', ', @fl) . "]\n" unless $o{nocon};
  $t .= "  data_size:\n    type: number\n    description: 데이터 볼륨 크기(GB)\n"; $t .= "    default: $def\n" unless $o{nodef};
  $t .= "    constraints:\n      - range: { min: $mn, max: $mx }\n" unless $o{nocon};
  $t .= "  db_password:\n    type: string\n    description: $N DB 비밀번호\n";
  $t .= $o{pwopen} ? "    default: $pw\n" : "    hidden: true\n";
  $t .= "  net:\n    type: string\n    description: 서버를 붙일 네트워크\n    default: private\n\nresources:\n";
  $t .= "  ${N}_port:\n    type: OS::Neutron::Port\n    properties:\n      network: { get_param: net }\n\n";
  if ($o{custom}) {
    $t .= "  ${N}_server:\n    type: $T\n    properties:\n      flavor: { get_param: flavor }\n      port: { get_resource: ${N}_port }\n      db_password: { get_param: db_password }\n\n" }
  else {
    $t .= "  ${N}_server:\n    type: OS::Nova::Server\n    properties:\n      image: ubuntu-22.04\n      flavor: { get_param: flavor }\n      networks:\n";
    $t .= $o{badnet} ? "        - network: { get_param: net }\n" : "        - port: { get_resource: ${N}_port }\n";
    $t .= "      user_data_format: RAW\n      user_data:\n        str_replace:\n          template: |\n            #!/bin/sh\n"
        . "            echo \"DB_PASSWORD=\$pw\" > /etc/$N.env\n          params:\n            \$pw: { get_param: db_password }\n\n" }
  $t .= "  ${N}_data:\n    type: OS::Cinder::Volume\n"; $t .= "    deletion_policy: $pol\n" unless $o{baddp};
  $t .= "    properties:\n      size: { get_param: data_size }\n"; $t .= "      deletion_policy: Keep\n" if $o{baddp};
  $t .= "\n  ${N}_attach:\n    type: OS::Cinder::VolumeAttachment\n    properties:\n      instance_uuid: { get_resource: ${N}_server }\n      volume_id: { get_resource: ${N}_data }\n\n";
  $t .= "outputs:\n  ${N}_ip:\n    description: $N 서버 주소\n";
  $t .= $o{badout} ? "    value: { get_resource: ${N}_port }\n" : "    value: { get_attr: [${N}_port, fixed_ips, 0, ip_address] }\n";
  $t .= "  db_hint:\n    description: 처음 로그인할 때 쓸 DB 비밀번호\n    value: { get_param: db_password }\n" if $o{pwopen};
  $t }
my %bad = (1 => { badver => 1, nocon => 1 }, 2 => { pwopen => 1 }, 3 => { badnet => 1, badout => 1 }, 4 => { baddp => 1 }, 5 => { custom => 1, nodef => 1 });
my %ref = (5 => { custom => 1, nodef => 1 });
wfile("$D/app.yaml", tmpl(%{ $bad{$q} })); wfile('/var/tmp/.lab_heat_ref.yaml', tmpl(%{ $ref{$q} || {} }));
wfile('/var/tmp/.lab_heat', "N=$N\nFL=" . join(',', @fl) . "\nMN=$mn\nMX=$mx\nPOL=$pol\nT=$T\nTF=$TF\nEFL=$efl\nESZ=$esz\n");
my $tk = "$N 서비스 스택 작업 요청\n";
$tk .= "- flavor 허용 값: " . join(', ', @fl) . "\n- data_size 범위: $mn ~ $mx (경계 포함)\n" if $q == 1;
$tk .= "- 보안 점검: db_password 가 stack show 에 그대로 보이고, 템플릿에 기본값이 적혀 있고, 출력 db_hint 가 비밀번호를 내보낸다\n" if $q == 2;
$tk .= "- 서버는 미리 만든 포트 ${N}_port 로 망에 붙는다(보안 그룹·고정 주소를 포트에 걸 예정)\n- 출력 ${N}_ip 는 그 포트의 첫 고정 IP 주소다\n" if $q == 3;
$tk .= ($pol eq 'Retain' ? "- 스택을 지워도 데이터 볼륨 ${N}_data 는 지우지 말고 그대로 남긴다\n" : "- 스택을 지울 때 데이터 볼륨 ${N}_data 는 지우되, 지우기 전에 스냅숏을 남긴다\n") if $q == 4;
$tk .= "- 사용자 타입: $T → $TF (app.yaml 과 같은 디렉터리)\n- flavor: $efl\n- data_size: $esz\n" if $q == 5;
wfile("$D/ticket.txt", $tk);
wfile("$D/$TF", "heat_template_version: 2018-08-31\n\ndescription: $T 의 구현\n\nparameters:\n  flavor:\n    type: string\n  port:\n    type: string\n"
  . "  db_password:\n    type: string\n    hidden: true\n\nresources:\n  server:\n    type: OS::Nova::Server\n    properties:\n      image: ubuntu-22.04\n"
  . "      flavor: { get_param: flavor }\n      networks:\n        - port: { get_param: port }\n") if $q == 5;
'''

CHK = r'''
my %E = map { /^(\w+)=(.*)$/ ? ($1, $2) : () } split /\n/, (rfile('/var/tmp/.lab_heat') // '');
my $N = $E{N} // exit 3; my $D = '/srv/lab/heat';
sub load { my $t = rfile(shift); return undef unless defined $t; my $r = eval { flat($t) }; print STDERR $@ if $@; $r }
sub num { my ($a, $b) = @_; defined $a && $a =~ /^-?\d+(\.\d+)?$/ && $a == $b }
sub same_except { my ($A, $R, @ex) = @_;
  my $s = sub { my $h = shift; join "\n", map { "$_\t$h->{$_}" } sort grep { my $k = $_; !grep { $k =~ $_ } @ex } keys %$h };
  $s->($A) eq $s->($R) }
sub items { my ($F, $p) = @_; my @v; for (my $k = 0; exists $F->{"$p/$k"}; $k++) { push @v, $F->{"$p/$k"} } @v }
my $m = shift @ARGV; my $ok = 0;
my $A = load($m =~ /^env/ ? "$D/env.yaml" : "$D/app.yaml") or exit 1;
my $R = load('/var/tmp/.lab_heat_ref.yaml') or exit 3;
my $desc = qr{^/description$};
if ($m eq 'parse') { $ok = ($A->{'/'} // '') eq '{map}' }
elsif ($m eq 'ver') { $ok = ($A->{'/heat_template_version'} // '') =~ /^(2018-08-31|rocky)$/ }
elsif ($m eq 'fcon') { my $want = join ',', sort split /,/, $E{FL};
  for (my $k = 0; exists $A->{"/parameters/flavor/constraints/$k"}; $k++) { my $p = "/parameters/flavor/constraints/$k/allowed_values";
    $ok = 1 if ($A->{$p} // '') eq '[seq]' && join(',', sort(items($A, $p))) eq $want } }
elsif ($m eq 'scon') {
  for (my $k = 0; exists $A->{"/parameters/data_size/constraints/$k"}; $k++) { my $p = "/parameters/data_size/constraints/$k/range";
    $ok = 1 if ($A->{$p} // '') eq '{map}' && num($A->{"$p/min"}, $E{MN}) && num($A->{"$p/max"}, $E{MX}) && 2 == grep { m{^\Q$p\E/[^/]+$} } keys %$A } }
elsif ($m eq 'rest1') { $ok = same_except($A, $R, $desc, qr{^/heat_template_version$}, qr{^/parameters/(flavor|data_size)/constraints(/|$)}) }
elsif ($m eq 'hidden') { $ok = ($A->{'/parameters/db_password/hidden'} // '') =~ /^(true|True|TRUE)$/ }
elsif ($m eq 'nodef') { $ok = !exists $A->{'/parameters/db_password/default'} }
elsif ($m eq 'noleak') { $ok = !exists $A->{'/outputs/db_hint'} && !grep { m{^/outputs/.*/get_param(/0)?$} && $A->{$_} eq 'db_password' } keys %$A }
elsif ($m eq 'rest2') { $ok = same_except($A, $R, $desc, qr{^/parameters/db_password/(hidden|default)$}, qr{^/outputs/db_hint(/|$)}) }
elsif ($m eq 'net') { my $p = "/resources/${N}_server/properties/networks";
  $ok = join('|', map { "$_=$A->{$_}" } sort grep { m{^\Q$p\E(/|$)} } keys %$A)
     eq "$p=[seq]|$p/0={map}|$p/0/port={map}|$p/0/port/get_resource=${N}_port" }
elsif ($m eq 'out') { my $p = "/outputs/${N}_ip/value";
  $ok = join('|', map { "$_=$A->{$_}" } sort grep { m{^\Q$p\E(/|$)} } keys %$A)
     eq "$p={map}|$p/get_attr=[seq]|$p/get_attr/0=${N}_port|$p/get_attr/1=fixed_ips|$p/get_attr/2=0|$p/get_attr/3=ip_address" }
elsif ($m eq 'rest3') { $ok = same_except($A, $R, $desc, qr{^/resources/${N}_server/properties/networks(/|$)}, qr{^/outputs/${N}_ip/value(/|$)}) }
elsif ($m eq 'dp') { my $v = $A->{"/resources/${N}_data/deletion_policy"} // ''; $ok = $v eq $E{POL} || $v eq lc $E{POL} }
elsif ($m eq 'dpprop') { $ok = !grep { m{^/resources/[^/]+/properties/deletion_policy$} } keys %$A }
elsif ($m eq 'rest4') { $ok = same_except($A, $R, $desc, qr{^/resources/${N}_data/(properties/)?deletion_policy$}) }
elsif ($m eq 'envparse') { my %S = map { $_ => 1 } qw(parameters resource_registry parameter_defaults encrypted_param_names event_sinks parameter_merge_strategies);
  my @top = grep { m{^/[^/]+$} } keys %$A;
  $ok = ($A->{'/'} // '') eq '{map}' && @top && !grep { !$S{substr $_, 1} || $A->{$_} eq '~' } @top }
elsif ($m eq 'envreg') { my $v = $A->{"/resource_registry/$E{T}"} // '';
  $ok = $v eq $E{TF} || $v eq "./$E{TF}" || $v eq "file://$D/$E{TF}" }
elsif ($m eq 'envdef') { $ok = ($A->{'/parameter_defaults/flavor'} // '') eq $E{EFL} && num($A->{'/parameter_defaults/data_size'}, $E{ESZ}) }
elsif ($m eq 'envpw') { $ok = !grep { m{/db_password$} } keys %$A }
elsif ($m eq 'envapp') { my $P = load("$D/app.yaml") or exit 1; $ok = same_except($P, $R, $desc) }
exit($ok ? 0 : 1);
'''


def gen(q):
    return (f"umask 022; rm -f /var/tmp/.lab_*; echo {gz64(LIB + GEN)} | base64 -d | gunzip > /tmp/.lab_gen.pl && perl /tmp/.lab_gen.pl {q}; "
            "r=$?; rm -f /tmp/.lab_gen.pl; [ $r = 0 ]")


def pl(mode):
    return f"echo {gz64(LIB + FLAT + CHK)} | base64 -d | gunzip > /tmp/.lab_chk.pl && perl /tmp/.lab_chk.pl {mode}"


H = '/srv/lab/heat'
FMT = ('\n\n채점은 YAML 구조(키와 값)를 읽어 봅니다. 블록 형식(`- ` 목록, 들여쓰기)과 흐름 형식(`[a, b]`, `{ k: v }`) 모두 되고 따옴표·주석도 괜찮습니다. '
       '들여쓰기는 공백으로 하고(탭 금지), 앵커·별칭(`&`, `*`)과 태그(`!`)는 쓰지 마세요. 샌드박스에는 Heat 가 없어 스택을 실제로 만들지는 않습니다.')

b = SetBuilder(1357, 'Heat 템플릿 손보기: 버전과 파라미터 제약, 비밀번호 숨기기, 포트·출력 잇기, 지워도 남는 볼륨, 환경 파일',
               'Heat 퀴즈에서 배운 HOT 템플릿을 직접 고칩니다. 잘못 적은 버전과 빠진 파라미터 제약을 넣고, 비밀번호 파라미터를 숨기고, '
               'get_resource·get_attr 로 서버와 포트, 출력을 잇고, 스택을 지워도 볼륨이 남게 삭제 정책을 걸고, 환경 파일에 parameter_defaults 와 '
               'resource_registry 를 씁니다. 샌드박스에는 Heat 가 없어 템플릿 파일을 고치고 구조를 채점합니다.',
               'linux', 'OpenStack', 41, 0, '🧱',
               [{"title": "Heat Orchestration Template (HOT) specification", "url": "https://docs.openstack.org/heat/latest/template_guide/hot_spec.html"},
                {"title": "Heat: Environments", "url": "https://docs.openstack.org/heat/latest/template_guide/environment.html"},
                {"title": "Heat: Template composition", "url": "https://docs.openstack.org/heat/latest/template_guide/composition.html"},
                {"title": "Heat 리소스 타입: OS::Neutron::Port", "url": "https://docs.openstack.org/heat/latest/template_guide/openstack.html#OS::Neutron::Port"}], 1357)
b.use_case = 'HOT 템플릿의 버전·파라미터 제약·숨김 값·리소스 참조·출력·삭제 정책을 바로잡고, 환경 파일로 기본값과 사용자 타입을 따로 둘 수 있어요.'

# ---------------------------------------------------------------- 1 버전과 파라미터 제약
SOL1 = f'''cd {H}; cat ticket.txt; head -20 app.yaml
sed -i 's/^heat_template_version: .*/heat_template_version: 2018-08-31/' app.yaml
fl=$(sed -n 's/^- flavor 허용 값: //p' ticket.txt)
mn=$(sed -n 's/^- data_size 범위: \\([0-9]*\\) ~ .*/\\1/p' ticket.txt); mx=$(sed -n 's/^- data_size 범위: [0-9]* ~ \\([0-9]*\\).*/\\1/p' ticket.txt)
# 각 파라미터의 type 줄 바로 아래에 constraints 를 넣는다
sed -i "/^  flavor:\\$/,/^    type:/ s/^    type: .*/&\\n    constraints:\\n      - allowed_values: [$fl]/" app.yaml
sed -i "/^  data_size:\\$/,/^    type:/ s/^    type: .*/&\\n    constraints:\\n      - range: {{ min: $mn, max: $mx }}/" app.yaml
sed -n '1,22p' app.yaml

# heat_template_version 은 Heat 가 아는 날짜(또는 rocky 같은 이름)여야 한다. 2018-31-08 처럼 월·일이 바뀐 값은 모르는 버전이라 템플릿 전체가 거부된다
# allowed_values 는 목록 밖 값을, range 는 min·max 를 벗어난 수를 스택을 만들기 전에 막는다. range 의 경계는 포함이고, 문자열 길이는 length 제약으로 건다
# 기본값도 제약을 지켜야 한다. 기본 flavor 가 허용 목록에 없으면 값을 안 준 사용자의 요청이 늘 실패한다'''
b.nt('잘못 적힌 버전과 빠진 파라미터 제약 넣기',
     f'`{H}/app.yaml` 은 위키 같은 사내 서비스 서버를 만드는 HOT 템플릿입니다. 첫 줄 `heat_template_version` 의 날짜가 잘못 적혀 Heat 가 템플릿을 받지 못하고, '
     f'아무 크기·아무 용량이나 들어와도 막지 못합니다. `{H}/ticket.txt` 의 요구대로 고치세요.\n\n'
     '1. `heat_template_version` 을 팀이 쓰는 rocky 판(`2018-08-31`)으로 고칩니다.\n'
     '2. `flavor` 파라미터에 `constraints` 를 더해, 티켓의 세 값만 받는 `allowed_values` 제약을 겁니다.\n'
     '3. `data_size` 파라미터에 티켓의 최솟값·최댓값으로 `range` 제약을 겁니다.\n\n'
     '나머지(다른 파라미터·리소스·출력)는 그대로 둡니다.' + FMT,
     'HOT 명세의 제약은 `constraints:` 아래 목록 항목 하나에 제약 하나를 적습니다. `allowed_values` 는 값 목록을, `range` 는 `min`·`max` 를 가진 맵을 받습니다. '
     '편집은 `vim` 으로 해도 되고, `sed` 의 `/시작/,/끝/ s/…/&\\n…/` 처럼 줄 범위 안에서 줄을 덧붙일 수도 있습니다.',
     SOL1, gen(1),
     [chk('템플릿을 YAML 로 읽을 수 있다', pl('parse')),
      chk('heat_template_version 이 rocky 판이다', pl('ver')),
      chk('flavor 에 티켓의 값만 받는 allowed_values 제약이 있다', pl('fcon')),
      chk('data_size 에 티켓의 경계로 range 제약이 있다', pl('scon')),
      chk('다른 파라미터·리소스·출력은 그대로다', pl('rest1'))])

# ---------------------------------------------------------------- 2 비밀번호 숨기기
SOL2 = f'''cd {H}; cat ticket.txt; grep -n -A4 'db_password:$' app.yaml; grep -n -A3 'db_hint:' app.yaml
# db_password: default 줄을 지우고 hidden: true 를 넣는다
sed -i '/^  db_password:$/,/^  [a-z_]*:$/ {{ /^    default:/d; s/^    type: string$/&\\n    hidden: true/ }}' app.yaml
# 출력 db_hint 를 통째로 지운다 (그 키 줄과 그 아래 더 들여 쓴 줄)
sed -i '/^  db_hint:$/,/^  [a-z_]*:$/ {{ /^  db_hint:$/d; /^    /d }}' app.yaml
grep -n -A4 'db_password:$' app.yaml; sed -n '/^outputs:/,$p' app.yaml

# hidden: true 는 stack show 같은 조회에서 값을 가린다(템플릿 파일 속 값까지 숨기지는 않는다). 그래서 기본값으로 적어 두면 안 된다
# 기본값이 없으면 스택을 만들 때 --parameter db_password=… 로 꼭 주어야 한다. 출력은 스택을 볼 수 있는 사람이면 stack output show 로 볼 수 있으니 비밀 값을 내보내지 않는다'''
b.nt('비밀번호 파라미터 숨기기',
     f'`{H}/ticket.txt` 에 보안 점검 결과가 있습니다. `{H}/app.yaml` 의 `db_password` 를 다음처럼 고치세요.\n\n'
     '1. 스택 정보를 볼 때 값이 가려지도록 `hidden: true` 를 줍니다.\n'
     '2. 템플릿에 적힌 기본값(`default`)을 지웁니다. 비밀번호는 스택을 만들 때 넘깁니다.\n'
     '3. 비밀번호를 그대로 내보내는 출력 `db_hint` 를 지웁니다.\n\n'
     '나머지(다른 파라미터·리소스·다른 출력)는 그대로 둡니다.' + FMT,
     'hidden 은 파라미터의 type·description 과 같은 높이(같은 들여쓰기)에 적는 속성입니다. 출력은 `outputs:` 아래 이름 하나가 출력 하나입니다.',
     SOL2, gen(2),
     [chk('템플릿을 YAML 로 읽을 수 있다', pl('parse')),
      chk('db_password 가 hidden: true 다', pl('hidden')),
      chk('db_password 에 기본값이 없다', pl('nodef')),
      chk('비밀번호를 내보내는 출력이 없다', pl('noleak')),
      chk('다른 파라미터·리소스·출력은 그대로다', pl('rest2'))])

# ---------------------------------------------------------------- 3 포트와 출력 잇기
SOL3 = f'''cd {H}; cat ticket.txt; grep -n -B2 -A2 'networks:' app.yaml; sed -n '/^outputs:/,$p' app.yaml
N=$(sed -n 's/^  \\([a-z]*\\)_port:$/\\1/p' app.yaml)
sed -i "s/^        - network: .*/        - port: {{ get_resource: ${{N}}_port }}/" app.yaml
sed -i "s/^    value: {{ get_resource: ${{N}}_port }}$/    value: {{ get_attr: [${{N}}_port, fixed_ips, 0, ip_address] }}/" app.yaml
grep -n -A1 'networks:' app.yaml; sed -n '/^outputs:/,$p' app.yaml

# get_resource 는 같은 템플릿의 리소스를 가리키며 그 ID 로 풀린다. 이렇게 이으면 Heat 는 포트를 먼저 만들고 서버를 만든다(의존 관계가 생긴다)
# network 를 주면 Nova 가 포트를 새로 만들어, 템플릿에 만든 포트(보안 그룹·고정 주소를 걸 곳)는 아무 데도 붙지 않는다
# get_attr 는 리소스의 속성을 읽는다. 포트의 fixed_ips 는 목록이라 [포트, fixed_ips, 0, ip_address] 처럼 경로를 이어 첫 항목의 주소를 꺼낸다
# 출력에 get_resource 를 쓰면 주소가 아니라 포트 ID 가 나온다'''
b.nt('서버를 포트에 잇고 출력으로 IP 내보내기',
     f'`{H}/app.yaml` 에는 포트 리소스(`OS::Neutron::Port`)가 있는데, 서버는 그 포트를 쓰지 않고 네트워크 이름으로 붙어 Nova 가 포트를 따로 만듭니다. '
     f'또 서버 주소를 알려 줄 출력은 주소 대신 포트 ID 를 내보냅니다. `{H}/ticket.txt` 대로 고치세요.\n\n'
     '1. 서버의 `networks` 항목이 템플릿 안 포트 리소스를 **get_resource** 로 가리키게 합니다(`port` 키 하나).\n'
     '2. IP 출력의 `value` 를 **get_attr** 로 바꿔, 그 포트의 `fixed_ips` 속성 **첫 항목의 `ip_address`** 를 내보냅니다.\n\n'
     '나머지는 그대로 둡니다.' + FMT,
     '`get_attr` 는 `[리소스, 속성, 그 안의 경로…]` 목록을 받습니다. 목록 안의 첫 항목은 번호 0 으로 고릅니다. 서버의 `networks` 는 목록이고 항목마다 `network`·`port` 같은 키를 씁니다.',
     SOL3, gen(3),
     [chk('템플릿을 YAML 로 읽을 수 있다', pl('parse')),
      chk('서버의 networks 가 포트 리소스를 get_resource 로 가리킨다', pl('net')),
      chk('IP 출력이 get_attr 로 포트의 첫 고정 IP 를 내보낸다', pl('out')),
      chk('다른 파라미터·리소스·출력은 그대로다', pl('rest3'))])

# ---------------------------------------------------------------- 4 삭제 정책
SOL4 = f'''cd {H}; cat ticket.txt; grep -n -A5 '_data:$' app.yaml
V=$(sed -n 's/^  \\([a-z]*_data\\):$/\\1/p' app.yaml)
grep -q 스냅숏 ticket.txt && P=Snapshot || P=Retain
sed -i '/^      deletion_policy:/d' app.yaml                       # properties 안의 잘못된 줄을 빼고
sed -i "/^  $V:\\$/,/^    type:/ s/^    type: .*/&\\n    deletion_policy: $P/" app.yaml   # type 과 같은 높이에 넣는다
grep -n -A5 '_data:$' app.yaml

# deletion_policy 는 type·properties 와 같은 높이의 리소스 속성이다. properties 안에 쓰면 그 리소스 타입이 모르는 속성이라 검증에서 실패한다
# 허용 값은 Delete(기본)·Retain·Snapshot 이다. Retain 은 실제 볼륨을 그대로 남기고, Snapshot 은 지우기 전에 스냅숏을 뜬다(지원하는 리소스만)
# Retain 으로 남은 볼륨은 이제 스택 밖 자원이라 따로 지우지 않으면 비용·쿼터를 계속 쓴다'''
b.nt('스택을 지울 때 볼륨을 어떻게 할지: 삭제 정책',
     f'`{H}/app.yaml` 의 데이터 볼륨에 누군가 삭제 정책을 넣었는데, 자리와 값이 틀려 검증에서 알 수 없는 속성으로 실패합니다. '
     f'`{H}/ticket.txt` 가 말하는 대로 스택을 지울 때 볼륨을 다루도록 **알맞은 삭제 정책을 알맞은 자리에** 넣고, 틀린 줄은 지우세요. '
     '다른 리소스에는 삭제 정책을 넣지 않습니다(지울 때 함께 지워져야 합니다).' + FMT,
     '삭제 정책은 리소스의 `properties` 안이 아니라, 리소스 이름 바로 아래(`type` 과 같은 들여쓰기)에 오는 속성입니다. HOT 명세가 허용하는 값 셋 중에서 고르세요.',
     SOL4, gen(4),
     [chk('템플릿을 YAML 로 읽을 수 있다', pl('parse')),
      chk('데이터 볼륨에 티켓에 맞는 deletion_policy 가 리소스 속성으로 있다', pl('dp')),
      chk('properties 안에는 deletion_policy 가 없다', pl('dpprop')),
      chk('다른 파라미터·리소스·출력은 그대로다', pl('rest4'))])

# ---------------------------------------------------------------- 5 환경 파일
SOL5 = f'''cd {H}; cat ticket.txt; ls; grep -n 'type:' app.yaml
T=$(sed -n 's/^- 사용자 타입: \\([^ ]*\\) → .*/\\1/p' ticket.txt); F=$(sed -n 's/^- 사용자 타입: .* → \\([^ ]*\\).*/\\1/p' ticket.txt)
FL=$(sed -n 's/^- flavor: //p' ticket.txt); SZ=$(sed -n 's/^- data_size: //p' ticket.txt)
cat > env.yaml <<EOF
resource_registry:
  "$T": $F

parameter_defaults:
  flavor: $FL
  data_size: $SZ
EOF
cat env.yaml

# 스택은 이렇게 만든다(여기서는 Heat 가 없어 실행하지 않는다). 비밀번호는 환경 파일에 두지 않고 명령에서 준다
#   openstack stack create -t app.yaml -e env.yaml --parameter db_password='…' 스택이름
# resource_registry 는 템플릿이 쓰는 타입 이름을 다른 템플릿 파일(또는 다른 타입)에 잇는다. 클라이언트가 그 파일을 읽어 함께 보낸다
# parameter_defaults 는 메인 템플릿과 중첩 템플릿 모두의 같은 이름 파라미터에 기본값을 준다. parameters 섹션은 메인 템플릿의 값만 정한다
# 환경 파일에 모르는 섹션 이름(예: parameter_default)을 쓰면 Heat 가 거부한다'''
b.nt('환경 파일에 기본값과 사용자 타입 적기',
     f'`{H}/app.yaml` 의 서버 리소스는 사용자 타입(`Lab::…::Server`)을 쓰고, 그 구현은 같은 디렉터리의 다른 템플릿 파일에 있습니다. '
     f'또 `flavor`·`data_size` 에는 기본값이 없습니다. 템플릿은 고치지 말고, `{H}/ticket.txt` 의 값으로 환경 파일 `{H}/env.yaml` 을 새로 쓰세요.\n\n'
     '1. `resource_registry` 에서 그 사용자 타입을 구현 템플릿 파일 이름에 잇습니다.\n'
     '2. `parameter_defaults` 에 티켓의 `flavor`·`data_size` 값을 적습니다.\n'
     '3. 비밀번호(`db_password`)는 환경 파일에 넣지 않습니다.\n\n'
     '환경 파일에는 Heat 가 아는 섹션만 쓰고, 빈 섹션은 두지 않습니다.' + FMT,
     '환경 파일도 YAML 이고 맨 위에 섹션 이름이 옵니다. 타입 이름에는 `::` 가 들어 있으니 키를 따옴표로 감싸 두면 읽기 편합니다. 파일 이름은 `app.yaml` 이 있는 디렉터리 기준으로 적으면 됩니다.',
     SOL5, gen(5),
     [chk('env.yaml 을 YAML 로 읽을 수 있고 Heat 가 아는 섹션만 있다', pl('envparse')),
      chk('resource_registry 가 사용자 타입을 구현 템플릿에 잇는다', pl('envreg')),
      chk('parameter_defaults 에 티켓의 값이 있다', pl('envdef')),
      chk('비밀번호는 환경 파일에 없다', pl('envpw')),
      chk('app.yaml 은 그대로다', pl('envapp'))])

# ---------------------------------------------------------------- 퀴즈 (생성기가 형식 3종을 요구한다)
b.choice('hidden 파라미터에 기본값을 적으면',
         '`db_password` 에 `hidden: true` 를 주고 `default: s3cret` 도 템플릿에 적어 두었습니다. 어떻게 될까요?',
         'hidden 이 무엇을 가리는지, 템플릿 파일 자체는 누가 볼 수 있는지 생각해 보세요.',
         ['템플릿을 볼 수 있는 사람에게 기본값이 그대로 보인다', 'Heat 가 기본값을 암호화해 템플릿에서 지운다',
          'stack show 에서도 값이 가려지지 않고 그대로 보인다', 'hidden 과 default 를 같이 쓰면 스택을 만들 수 없다'], 0,
         'hidden 은 스택 정보를 조회할 때 파라미터 값을 가릴 뿐, 템플릿 파일에 적힌 글자는 그대로입니다. 비밀 값은 기본값으로 두지 말고 만들 때 넘깁니다.')
b.fill('환경 파일을 주는 옵션',
       '템플릿과 환경 파일로 스택을 만드는 명령입니다. 빈칸을 채우세요.',
       '템플릿은 `-t` 로 줍니다. 환경(environment)을 주는 짧은 옵션입니다.',
       'openstack stack create -t app.yaml {0} env.yaml --parameter db_password=... wiki', ['-e', '-t', '-f', '--wait'], [0],
       '-e(--environment) 로 환경 파일을 주고, 여러 번 줄 수 있습니다. -f 는 출력 형식, --wait 는 스택이 끝날 때까지 기다리는 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/lab/heat/ticket.txt; head -20 /srv/lab/heat/app.yaml

# 월과 일이 바뀐 날짜를 고친다
```edit /srv/lab/heat/app.yaml
-heat_template_version: 2018-31-08
+heat_template_version: 2018-08-31
```

# type 과 같은 들여쓰기로 constraints 를 넣는다. 허용 값은 목록으로, 범위는 min 과 max 로 적는다
```edit /srv/lab/heat/app.yaml
   flavor:
     type: string
+    constraints:
+      - allowed_values: [c1.medium, r1.large, c1.large]
```

```edit /srv/lab/heat/app.yaml
   data_size:
     type: number
+    constraints:
+      - range: { min: 20, max: 500 }
```

head -24 /srv/lab/heat/app.yaml

# heat_template_version 은 Heat 가 아는 날짜(또는 rocky 같은 이름)여야 한다. 2018-31-08 처럼 월·일이 바뀐 값은 모르는 버전이라 템플릿 전체가 거부된다
# allowed_values 는 목록 밖 값을, range 는 min·max 를 벗어난 수를 스택을 만들기 전에 막는다. range 의 경계는 포함이고, 문자열 길이는 length 제약으로 건다
# 기본값도 제약을 지켜야 한다. 기본 flavor 가 허용 목록에 없으면 값을 안 준 사용자의 요청이 늘 실패한다''',
    2: EX + '''cat /srv/lab/heat/ticket.txt /srv/lab/heat/app.yaml

# 기본값 줄을 지우고 hidden: true 를 넣는다
```edit /srv/lab/heat/app.yaml
     description: board DB 비밀번호
-    default: changeme863
+    hidden: true
```

# 비밀번호를 내보내는 출력을 지운다
```edit /srv/lab/heat/app.yaml
-  db_hint:
-    description: 처음 로그인할 때 쓸 DB 비밀번호
-    value: { get_param: db_password }
```

grep -A4 'db_password:$' /srv/lab/heat/app.yaml; sed -n '/^outputs:/,$p' /srv/lab/heat/app.yaml

# hidden: true 는 stack show 같은 조회에서 값을 가린다(템플릿 파일 속 값까지 숨기지는 않는다). 그래서 기본값으로 적어 두면 안 된다
# 기본값이 없으면 스택을 만들 때 --parameter db_password=… 로 꼭 주어야 한다. 출력은 스택을 볼 수 있는 사람이면 stack output show 로 볼 수 있으니 비밀 값을 내보내지 않는다''',
    3: EX + '''cat /srv/lab/heat/ticket.txt /srv/lab/heat/app.yaml

# 네트워크 이름 대신, 템플릿이 만든 포트를 get_resource 로 가리킨다
```edit /srv/lab/heat/app.yaml
       networks:
-        - network: { get_param: net }
+        - port: { get_resource: docs_port }
```

# get_resource 는 포트의 ID 를 준다. 주소는 get_attr 로 fixed_ips 의 첫 항목(0)에서 ip_address 를 꺼낸다
```edit /srv/lab/heat/app.yaml
-    value: { get_resource: docs_port }
+    value: { get_attr: [docs_port, fixed_ips, 0, ip_address] }
```

grep -A1 'networks:' /srv/lab/heat/app.yaml; sed -n '/^outputs:/,$p' /srv/lab/heat/app.yaml

# get_resource 는 같은 템플릿의 리소스를 가리키며 그 ID 로 풀린다. 이렇게 이으면 Heat 는 포트를 먼저 만들고 서버를 만든다(의존 관계가 생긴다)
# network 를 주면 Nova 가 포트를 새로 만들어, 템플릿에 만든 포트(보안 그룹·고정 주소를 걸 곳)는 아무 데도 붙지 않는다
# get_attr 는 리소스의 속성을 읽는다. 포트의 fixed_ips 는 목록이라 [포트, fixed_ips, 0, ip_address] 처럼 경로를 이어 첫 항목의 주소를 꺼낸다
# 출력에 get_resource 를 쓰면 주소가 아니라 포트 ID 가 나온다''',
    4: EX + '''cat /srv/lab/heat/ticket.txt; grep -A5 '_data:$' /srv/lab/heat/app.yaml

# deletion_policy 는 properties 안이 아니라 type 과 같은 높이에 적는다. 티켓이 볼륨을 남기라고 하면 Retain, 스냅숏을 뜨고 지우라고 하면 Snapshot 을 적는다. 이 예시는 뒤의 경우다
```edit /srv/lab/heat/app.yaml
   blog_data:
     type: OS::Cinder::Volume
+    deletion_policy: Snapshot
     properties:
       size: { get_param: data_size }
-      deletion_policy: Keep
```

grep -A5 '_data:$' /srv/lab/heat/app.yaml

# deletion_policy 는 type·properties 와 같은 높이의 리소스 속성이다. properties 안에 쓰면 그 리소스 타입이 모르는 속성이라 검증에서 실패한다
# 허용 값은 Delete(기본)·Retain·Snapshot 이다. Retain 은 실제 볼륨을 그대로 남기고, Snapshot 은 지우기 전에 스냅숏을 뜬다(지원하는 리소스만)
# Retain 으로 남은 볼륨은 이제 스택 밖 자원이라 따로 지우지 않으면 비용·쿼터를 계속 쓴다''',
    5: EX + '''cat /srv/lab/heat/ticket.txt; ls /srv/lab/heat; grep 'type:' /srv/lab/heat/app.yaml

# 사용자 타입을 구현 파일에 잇고, 기본값 두 개를 적는다. 비밀번호는 넣지 않는다
```edit /srv/lab/heat/env.yaml
+resource_registry:
+  "Lab::Chat::Server": chat_server.yaml
+
+parameter_defaults:
+  flavor: m1.small
+  data_size: 80
```

# 스택은 이렇게 만든다(여기서는 Heat 가 없어 실행하지 않는다). 비밀번호는 환경 파일에 두지 않고 명령에서 준다
#   openstack stack create -t app.yaml -e env.yaml --parameter db_password='…' 스택이름
# resource_registry 는 템플릿이 쓰는 타입 이름을 다른 템플릿 파일(또는 다른 타입)에 잇는다. 클라이언트가 그 파일을 읽어 함께 보낸다
# parameter_defaults 는 메인 템플릿과 중첩 템플릿 모두의 같은 이름 파라미터에 기본값을 준다. parameters 섹션은 메인 템플릿의 값만 정한다
# 환경 파일에 모르는 섹션 이름(예: parameter_default)을 쓰면 Heat 가 거부한다''',
})

if __name__ == '__main__':
    preview(b)
