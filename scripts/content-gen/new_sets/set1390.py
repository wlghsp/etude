import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1390: 가상화 단원 72 쉬운 실습 — 퀴즈 474(virsh 볼륨: vol-create·clone·wipe·delete·resize·--delta) 바로 뒤, 609 앞에 둔다
#   (5번은 퀴즈 473 의 net-update·--parent-index). 실습 5개 + 퀴즈 2개(choice·fill), is_advanced=0.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 가상화 실습 비율(문제 기준) 37.1%. 규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조".
# 주제: 현장에서 모은 virsh 출력 사본을 읽고, 할 일에 맞는 virsh 명령을 적는다.
#   1) 해지 고객의 볼륨만 골라 vol-wipe 뒤 vol-delete(이름 앞부분만 같은 다른 고객 볼륨 함정)
#   2) 볼륨 두 개 늘리기: 꺼진 VM 의 볼륨은 vol-resize(크기나 --delta), 켜진 VM 의 볼륨은 blockresize(list --all·domblklist 사본으로 가림)
#   3) 최신 템플릿 볼륨을 vol-clone(v9 와 v10 처럼 글자순과 번호순이 다른 함정)
#   4) vol-dumpxml 사본을 본떠 새 볼륨 XML 을 쓰고 vol-create(씬: allocation 0)
#   5) IPv4 <ip> 와 IPv6 <ip> 가 하나씩(둘 다 <dhcp>) 있는 가상 네트워크에서 맞는 쪽에 고정 할당을 net-update --parent-index 로 넣기(--live --config).
#      IPv4 는 <host mac ip>, IPv6 는 mac 을 못 쓰고 <host name ip>. (리뷰 반영: libvirt 는 <dhcp> 를 IPv4 <ip> 하나·IPv6 <ip> 하나에만 허용해
#      IPv4 서브넷 셋에 각각 <dhcp> 를 두는 처음 설계는 정의할 수 없었다)
# 겹침 점검(2026-12-22): 가상화 분야 실습 문제 제목 전체(단원 48·72), new_sets·migrations 를 grep —
#   vol-wipe·vol-resize·vol-clone·vol-create(XML 파일)·blockresize·parent-index 실습 없음. 609:3 은 vol-create-as 한 줄, 609:5 는 쓰이지 않는 볼륨 찾기,
#   1352:4 는 VM 을 지우기 전에 함께 지울 디스크 고르기(undefine --remove-all-storage 류), 1033 은 고아 이미지, 1354 는 풀 XML·남은 공간,
#   1010:5·7 은 net-update 로 고정 할당 넣기(IPv4 하나) — 여기서는 IPv4·IPv6 가 함께 있을 때 --parent-index 와 주소 체계별 host 꼴을 고르는 것만 새롭다.
#   1387(같은 회차) 3번은 꺼진 VM 의 qemu-img resize 를 진짜로 하는 것이고, 여기 2번은 virsh 로 켜진 VM·꺼진 VM 을 가르는 명령 적기다.
# 샌드박스 linux(etude-linux): libvirt·virsh 가 없어 /srv/virsh/*.txt 출력 사본(문서용 대역 192.0.2.0/24·198.51.100.0/24·203.0.113.0/24·2001:db8::/32)을 읽고 명령을 파일에 적는다.
#   setup·채점은 perl(JSON::PP). python3 는 쓰지 않는다. 명령 형식은 virsh(1) 기준: vol-wipe·vol-delete·vol-resize·vol-clone 은 --pool 과 볼륨 이름(또는 볼륨 경로만),
#   blockresize 의 크기는 접미사가 없으면 KiB, vol-resize 는 바이트라 G 접미사를 요구한다. net-update 의 --parent-index 는 0 부터 센다(퀴즈 473 해설).
#   볼륨 XML 에서 allocation 을 빼면 만들 때 다 할당된다는 것은 libvirt formatstorage 문서 기준이다(실제 libvirt 로 확인하지 않음).
# 학습자가 적은 명령은 채점이 실행하지 않고 파싱만 한다. 기대값은 /var/tmp/.lab_vv (위협 모델 안).

S = '/srv/virsh'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


GEN = r'''use strict; use warnings; use List::Util qw(shuffle); use JSON::PP;
umask 022;
my $S = '/srv/virsh';
system("rm -rf $S /var/tmp/.lab_vv /tmp/cleanup.sh /tmp/resize.txt /tmp/clone.txt /tmp/create.txt /tmp/netupdate.txt");
mkdir $S;
sub r { int(rand($_[0])) }
sub pick { $_[r(scalar @_)] }
sub put { my ($n, $t) = @_; open my $f, '>', "$S/$n"; print $f $t; close $f }
sub gib { sprintf('%.2f GiB', $_[0]) }
sub vlist { my ($pool, @v) = @_; my $o = sprintf(" %-26s %-48s %-5s %-12s %s\n", 'Name', 'Path', 'Type', 'Capacity', 'Allocation') . ' ' . ('-' x 108) . "\n";
  $o .= sprintf(" %-26s %-48s %-5s %-12s %s\n", $_->[0], "/var/lib/libvirt/$pool/$_->[0]", 'file', gib($_->[1]), gib($_->[2])) for @v; $o . "\n" }
my %e;
# 1) tenants 풀
my $cu = pick(qw(acme hanbit nuri)); my @tv;
my @mine = map { "$cu-$_.qcow2" } (shuffle qw(web db files backup mail))[0 .. 1 + r(3)];
my @other = ("${cu}2-web.qcow2", "${cu}corp-db.qcow2", "my$cu-files.qcow2", map { "$_-" . pick(qw(web db app)) . ".qcow2" } (shuffle qw(dasom gaon sora bomi))[0..2]);
for my $n (sort @mine, @other) { my $c = pick(20, 40, 50, 100, 200); push @tv, [$n, $c, int(rand($c * 60)) / 100] }
put('vol-list-tenants.txt', "\$ virsh vol-list --pool tenants --details\n" . vlist('tenants', @tv));
$e{wipe} = [sort @mine];
# 2) images 풀, VM 목록과 블록 목록
my @vm = shuffle qw(web01 web02 app03 db05 mq01 erp02);
my ($off, $on) = @vm[0, 1];
my %st = map { $_ => pick('running', 'shut off') } @vm; $st{$off} = 'shut off'; $st{$on} = 'running';
my (@iv, %cap);
for my $v (@vm) { push @iv, ["$v.qcow2", 40, int(rand(1500)) / 100]; my $c = pick(50, 60, 80, 100); $cap{$v} = $c; push @iv, ["$v-data.qcow2", $c, int(rand($c * 70)) / 100] }
my @ver = ((shuffle 3..9)[0..1], 10 + r(3)); my @tv2 = map { "tmpl-ubuntu22-v$_" } @ver;
my $newest = 'tmpl-ubuntu22-v' . (sort { $b <=> $a } @ver)[0] . '.qcow2';
push @iv, ["$_.qcow2", 20, 2.1 + r(200) / 100] for @tv2, 'tmpl-rocky9-v' . (13 + r(5)), 'tmpl-ubuntu20-v' . (14 + r(5));
@iv = sort { $a->[0] cmp $b->[0] } @iv;
put('vol-list-images.txt', "\$ virsh vol-list --pool images --details\n" . vlist('images', @iv));
my $id = 2; my $l = "\$ virsh list --all\n Id   Name    State\n" . (' ' . '-' x 26) . "\n";
$l .= sprintf(" %-4s %-7s %s\n", $st{$_} eq 'running' ? $id++ : '-', $_, $st{$_}) for sort @vm;
put('list-all.txt', "$l\n");
my $bl = '';
for my $v (sort @vm) { my @d = (['vda', "$v.qcow2"], ['vdb', "$v-data.qcow2"]); my %tg = (0 => 'vda', 1 => pick(qw(vdb vdc sdb)));
  $bl .= "\$ virsh domblklist $v\n Target   Source\n " . ('-' x 50) . "\n"; my $i = 0; $bl .= sprintf(" %-8s /var/lib/libvirt/images/%s\n", $tg{$i++}, $_->[1]) for @d; $bl .= "\n";
  $e{ondev} = $tg{(grep { $d[$_][1] eq "$on-data.qcow2" } 0..1)[0]} if $v eq $on }
put('domblklist.txt', $bl);
my $add1 = pick(20, 30, 40); my $add2 = pick(20, 50, 100);
$e{off} = { vol => "$off-data.qcow2", cur => $cap{$off}, new => $cap{$off} + $add1 };
$e{on} = { vm => $on, vol => "$on-data.qcow2", new => $cap{$on} + $add2 };
# 3) 복제
my $nv = pick(qw(web07 api04 mq03)); $e{clone} = { src => $newest, dst => "$nv.qcow2" };
# 4) 볼륨 XML
my $dv = pick(qw(db09 db11 pg03)) . '-data.qcow2'; my $dc = pick(150, 200, 300, 500);
$e{xml} = { name => $dv, cap => $dc, file => "$S/" . ($dv =~ s/\.qcow2$//r) . '.xml' };
my $k = (shuffle grep { $_->[0] =~ /-data/ } @iv)[0];
put('vol-dumpxml-' . ($k->[0] =~ s/\.qcow2$//r) . '.txt', "\$ virsh vol-dumpxml $k->[0] --pool images\n" . <<"X");
<volume type='file'>
  <name>$k->[0]</name>
  <key>/var/lib/libvirt/images/$k->[0]</key>
  <capacity unit='bytes'>@{[ $k->[1] * 1073741824 ]}</capacity>
  <allocation unit='bytes'>@{[ int($k->[2] * 1073741824 / 4096) * 4096 ]}</allocation>
  <physical unit='bytes'>@{[ int($k->[2] * 1073741824 / 4096) * 4096 + 1835008 ]}</physical>
  <target>
    <path>/var/lib/libvirt/images/$k->[0]</path>
    <format type='qcow2'/>
    <permissions>
      <mode>0600</mode>
      <owner>0</owner>
      <group>0</group>
    </permissions>
    <compat>1.1</compat>
    <clusterSize unit='B'>65536</clusterSize>
    <features/>
  </target>
</volume>
X
$e{xml}{tmpl} = $k->[0];
# 5) IPv4 <ip> 하나와 IPv6 <ip> 하나(둘 다 dhcp)인 네트워크. 어느 쪽이 먼저인지, 어느 쪽에 넣을지는 무작위
my $v4 = pick('192.0.2', '198.51.100', '203.0.113'); my $v6 = sprintf('2001:db8:%x:%x', 1 + r(4000), 1 + r(250));
my @ips = ( ["<ip address='$v4.1' netmask='255.255.255.0'>", "<range start='$v4.100' end='$v4.199'/>", 4],
            ["<ip family='ipv6' address='$v6\::1' prefix='64'>", "<range start='$v6\::100' end='$v6\::1ff'/>", 6] );
@ips = shuffle @ips;
my $fam = pick(4, 6); my $pi = (grep { $ips[$_][2] == $fam } 0 .. 1)[0];
my $tip = $fam == 4 ? "$v4." . (20 + r(60)) : "$v6\::" . (20 + r(60));
my $hm = sprintf('52:54:00:%02x:%02x:%02x', r(256), r(256), r(256)); my $hv = pick(qw(ldap01 ntp01 dns02));
my $nx = "\$ virsh net-dumpxml lab\n<network>\n  <name>lab</name>\n  <uuid>8d1f3a52-" . sprintf('%04x', r(65536)) . "-4c7e-9a10-2b6f5e9c0d1a</uuid>\n  <forward mode='nat'/>\n  <bridge name='virbr5' stp='on' delay='0'/>\n";
for my $p (@ips) { $nx .= "  $p->[0]\n    <dhcp>\n      $p->[1]\n    </dhcp>\n  </ip>\n" }
$nx .= "</network>\n";
put('net-dumpxml-lab.txt', $nx);
$e{net} = { idx => $pi, mac => $hm, ip => $tip, fam => $fam, name => $hv };
put('ticket.txt', "virsh 작업 메모 (출력 사본은 $S 에 있다)\n"
 . "1) 고객 '$cu' 가 해지했다. tenants 풀에서 이 고객의 볼륨(이름이 '$cu-' 로 시작)을 데이터가 남지 않게 지운 뒤 볼륨을 없앤다\n"
 . "2) $off-data.qcow2 를 $e{off}{new}GiB 로, $on-data.qcow2 를 $e{on}{new}GiB 로 늘린다(둘 다 images 풀). VM 은 지금 상태 그대로 둔다(켜진 VM 을 끄지 않는다)\n"
 . "3) 새 VM $nv 의 디스크($nv.qcow2)는 images 풀의 Ubuntu 22.04 템플릿(tmpl-ubuntu22-vN) 가운데 가장 새 판에서 복제한다\n"
 . "4) images 풀에 새 볼륨 $dv 를 만든다: qcow2, 크기 ${dc}GiB, 만들 때는 공간을 잡지 않는다(씬). 정의 파일은 $e{xml}{file}\n"
 . "5) 가상 네트워크 lab 에서 $hv(MAC $hm, 게스트 호스트 이름 $hv)가 늘 $tip 을 받게 한다. 지금 바로, 그리고 네트워크를 다시 시작한 뒤에도\n");
open my $o, '>', '/var/tmp/.lab_vv'; print $o encode_json(\%e); close $o;
'''

CK = r'''use strict; use warnings; use JSON::PP;
sub slurp { local $/; open my $f, '<', $_[0] or return undef; my $t = <$f>; close $f; $t }
my $e = decode_json(slurp('/var/tmp/.lab_vv') // exit 1);
# 주석·빈 줄을 빼고, 줄 끝 \ 로 이은 줄을 붙이고, sudo·virsh·연결 옵션을 떼어 하위 명령부터 돌려준다. virsh 가 아닌 줄은 빼고 센다
sub cmds { my $t = slurp($_[0]) // exit 1; $t =~ s/\\\n[ \t]*/ /g; my @r;
  for my $l (split /\n/, $t) { $l =~ s/^\s+|\s+$//g; next if $l eq '' || $l =~ /^#/; $l =~ s/^sudo\s+//;
    next unless $l =~ s/^virsh\s+//; $l =~ s/^(?:-c|--connect)(?:\s+|=)\S+\s+//; push @r, $l } @r }
# 토큰으로 나누기(작은따옴표·큰따옴표 묶음 하나)
sub toks { my $l = shift; my @t; while ($l =~ /\G\s*("([^"]*)"|'([^']*)'|(\S+))/gc) { push @t, defined $2 ? $2 : defined $3 ? $3 : $4 } @t }
# --이름 값 / --이름=값 을 뽑아 내고 나머지 위치 인자를 돌려준다
sub opts { my ($t, $valued) = @_; my (%o, @p); my %v = map { $_ => 1 } @$valued;
  for (my $i = 0; $i < @$t; $i++) { my $x = $t->[$i];
    if ($x =~ /^--([\w-]+)=(.*)$/) { $o{$1} = $2 } elsif ($x =~ /^--([\w-]+)$/) { if ($v{$1}) { $o{$1} = $t->[++$i] } else { $o{$1} = 1 } } else { push @p, $x } }
  (\%o, \@p) }
# 볼륨 지정: 이름 + --pool 풀, 또는 풀 경로
sub volname { my ($o, $v, $pool) = @_; return undef unless defined $v;
  if ($v =~ m{^/var/lib/libvirt/$pool/([^/]+)$}) { return undef if defined $o->{pool} && $o->{pool} ne $pool; return $1 }
  return undef if $v =~ m{/}; return (defined $o->{pool} && $o->{pool} eq $pool) ? $v : undef }
# 크기: G·GiB(대소문자 무관) 접미사, 또는 정확한 바이트(B·b 접미사)를 GiB 로
sub gsize { my $s = shift // return undef; return $1 if $s =~ /^(\d+)(?:G|GiB)$/i; return $1 / 1073741824 if $s =~ /^(\d+)B$/i && $1 % 1073741824 == 0; undef }
'''

C1 = CK + r'''my @c = cmds('/tmp/cleanup.sh'); my (%w, %d, @bad); my $i = 0;
for my $l (@c) { $i++; my @t = toks($l); my $op = shift @t; next unless $op =~ /^vol-(wipe|delete)$/;
  my ($o, $p) = opts(\@t, ['pool', 'algorithm']); exit 1 unless @$p == 1; my $n = volname($o, $p->[0], 'tenants'); exit 1 unless defined $n;
  exit 1 if $o->{'print-xml'};
  if ($op eq 'vol-wipe') { $w{$n} //= $i } else { $d{$n} //= $i } }
my $want = join ' ', @{$e->{wipe}};
exit 1 unless join(' ', sort keys %w) eq $want && join(' ', sort keys %d) eq $want;
for my $n (keys %d) { exit 1 unless $w{$n} < $d{$n} } exit 0;'''

C2a = CK + r'''my @c = cmds('/tmp/resize.txt'); my $ok = 0; my $f = $e->{off};
for my $l (@c) { my @t = toks($l); my $op = shift @t; next unless $op eq 'vol-resize';
  my ($o, $p) = opts(\@t, ['pool']); exit 1 unless @$p == 2; my $n = volname($o, $p->[0], 'images'); exit 1 unless defined $n && $n eq $f->{vol};
  my $g = gsize($p->[1]); exit 1 unless defined $g; exit 1 if $o->{shrink};
  exit 1 unless ($o->{delta} ? $f->{cur} + $g : $g) == $f->{new}; $ok++ } exit($ok == 1 ? 0 : 1);'''
C2b = CK + r'''my @c = cmds('/tmp/resize.txt'); my $ok = 0; my $f = $e->{on};
for my $l (@c) { my @t = toks($l); my $op = shift @t; next unless $op eq 'blockresize';
  my ($o, $p) = opts(\@t, ['domain', 'path', 'size']); my @a = @$p; unshift @a, $o->{domain} if defined $o->{domain};
  my $dom = shift @a; my $path = defined $o->{path} ? $o->{path} : shift @a; my $size = defined $o->{size} ? $o->{size} : shift @a;
  exit 1 unless defined $dom && $dom eq $f->{vm} && !@a;
  exit 1 unless defined $path && ($path eq $e->{ondev} || $path eq "/var/lib/libvirt/images/$f->{vol}");
  my $g = gsize($size); exit 1 unless defined $g && $g == $f->{new}; $ok++ } exit($ok == 1 ? 0 : 1);'''
C2c = CK + r'''my @c = cmds('/tmp/resize.txt'); exit 1 unless @c == 2; for my $l (@c) { exit 1 unless $l =~ /^(vol-resize|blockresize)\s/ } exit 0;'''

C3 = CK + r'''my @c = cmds('/tmp/clone.txt'); exit 1 unless @c == 1; my @t = toks($c[0]); exit 1 unless shift(@t) eq 'vol-clone';
my ($o, $p) = opts(\@t, ['pool']); exit 1 if $o->{'print-xml'}; exit 1 unless @$p == 2;
my $s = volname($o, $p->[0], 'images'); exit 1 unless defined $s && $s eq $e->{clone}{src};
exit 1 unless $p->[1] eq $e->{clone}{dst}; exit 1 unless defined $o->{pool} ? $o->{pool} eq 'images' : 1; exit 0;'''

C4a = CK + r'''my $x = $e->{xml}; my $t = slurp($x->{file}) // exit 1; $t =~ s/"/'/g;
exit 1 unless $t =~ /^\s*(<\?xml[^>]*\?>\s*)?<volume\b[^>]*>.*<\/volume>\s*$/s;
exit 1 unless $t =~ /<name>\s*\Q$x->{name}\E\s*<\/name>/; exit 1 if index($t, $x->{tmpl}) >= 0;
sub sz { my ($t, $tag) = @_; my @m = $t =~ /<$tag\b([^>]*)>\s*(\d+)\s*<\/$tag>/g; return undef unless @m == 2; my ($a, $n) = @m; my ($u) = $a =~ /unit\s*=\s*'([^']*)'/; $u //= 'bytes';
  my %f = (bytes => 1, b => 1, g => 1073741824, gib => 1073741824, gb => 1e9, m => 1048576, mib => 1048576, k => 1024, kib => 1024); my $m = $f{lc $u} // return undef; $n * $m }
my $c = sz($t, 'capacity'); exit 1 unless defined $c && $c == $x->{cap} * 1073741824;
my $al = sz($t, 'allocation'); exit 1 unless defined $al && $al == 0;
exit 1 unless $t =~ /<target>.*<format\s+type\s*=\s*'qcow2'\s*\/>.*<\/target>/s;
if ($t =~ /<path>\s*([^<]*?)\s*<\/path>/) { exit 1 unless $1 eq "/var/lib/libvirt/images/$x->{name}" } exit 0;'''
C4b = CK + r'''my $x = $e->{xml}; my @c = cmds('/tmp/create.txt'); exit 1 unless @c == 1; my @t = toks($c[0]); exit 1 unless shift(@t) eq 'vol-create';
my ($o, $p) = opts(\@t, ['pool', 'file']); my @a = @$p; my $pool = $o->{pool} // shift @a; my $file = $o->{file} // shift @a;
exit 1 if @a; exit 1 unless defined $pool && $pool eq 'images' && defined $file;
$file = "/srv/virsh/$file" unless $file =~ m{^/}; exit 1 unless $file eq $x->{file}; exit 0;'''

C5 = CK + r'''my $n = $e->{net}; my @c = cmds('/tmp/netupdate.txt'); exit 1 unless @c == 1; my @t = toks($c[0]); exit 1 unless shift(@t) eq 'net-update';
my ($o, $p) = opts(\@t, ['network', 'command', 'section', 'xml', 'parent-index']); my @a = @$p;
my $net = $o->{network} // shift @a; my $cmd = $o->{command} // shift @a; my $sec = $o->{section} // shift @a; my $xml = $o->{xml} // shift @a;
exit 1 if @a; exit 1 unless defined $xml && ($net // '') eq 'lab' && ($cmd // '') =~ /^(add|add-last|add-first)$/ && ($sec // '') eq 'ip-dhcp-host';
$xml =~ s/"/'/g; exit 1 unless $xml =~ /^\s*<host\b[^>]*\/>\s*$/;
my ($m) = $xml =~ /\bmac\s*=\s*'([^']+)'/; my ($ip) = $xml =~ /\bip\s*=\s*'([^']+)'/; my ($nm) = $xml =~ /\bname\s*=\s*'([^']+)'/;
exit 1 unless lc($ip // '') eq lc($n->{ip});
if ($n->{fam} == 4) { exit 1 unless lc($m // '') eq $n->{mac} }
else { exit 1 if defined $m; exit 1 unless ($nm // '') eq $n->{name} }
exit 1 unless defined $o->{'parent-index'} && $o->{'parent-index'} =~ /^\d+$/ && $o->{'parent-index'} == $n->{idx};
exit 1 unless $o->{live} && $o->{config}; exit 1 if $o->{current}; exit 0;'''

SETUP = pl(GEN)

b = SetBuilder(1390, 'virsh 볼륨·네트워크 명령 고르기: 해지 고객 볼륨 지우기, 켜진 VM 과 꺼진 VM 의 볼륨 늘리기, 최신 템플릿 복제, 볼륨 XML 로 만들기, IPv4·IPv6 네트워크에 고정 할당',
               '앞 퀴즈에서 본 virsh 볼륨 명령(vol-wipe·vol-delete·vol-resize·vol-clone·vol-create)과 net-update 의 --parent-index 를 현장 출력 사본을 읽고 직접 적습니다. '
               '해지 고객 볼륨만 골라 지우고, VM 이 켜져 있는지에 따라 늘리는 명령을 가르고, 번호순으로 가장 새 템플릿을 고르고, dumpxml 을 본떠 볼륨 XML 을 쓰고, '
               'IPv4·IPv6 가 함께 있는 네트워크에서 고정 할당을 넣을 곳과 꼴을 고릅니다. 샌드박스에는 libvirt 가 없어 출력 사본으로 합니다.',
               'linux', '가상화', 72, 0, '📦',
               [{"title": "virsh(1) — Storage volume commands", "url": "https://libvirt.org/manpages/virsh.html#storage-volume-commands"},
                {"title": "virsh(1) — blockresize", "url": "https://libvirt.org/manpages/virsh.html#blockresize"},
                {"title": "virsh(1) — net-update", "url": "https://libvirt.org/manpages/virsh.html#net-update"},
                {"title": "libvirt: Storage volume XML", "url": "https://libvirt.org/formatstorage.html#storage-volume-xml"}], 1390)
b.use_case = '고객 데이터 정리, VM 디스크 늘리기, 템플릿에서 새 VM 디스크 만들기, 고정 IP 할당처럼 스토리지 풀과 가상 네트워크를 virsh 로 다루는 일을 출력만 보고 바로 명령으로 옮길 수 있어요.'

INTRO = (f'`{S}/ticket.txt` 에 작업 메모가 있고, 같은 디렉터리에 현장에서 모은 `virsh` 출력 사본(`*.txt`, 첫 줄이 실행한 명령)이 있습니다. '
         '이 샌드박스에는 libvirt 가 없어 명령을 실행하지 않고 **파일에 적기만** 합니다(채점도 실행하지 않고 읽기만 합니다). 볼륨은 `--pool 풀이름` 과 볼륨 이름으로, '
         '또는 볼륨의 전체 경로로 가리킵니다.\n\n')

# 1
b.nt('해지한 고객의 볼륨만 지우기 전에 덮어쓰기',
     INTRO + 'ticket 1번의 고객 볼륨을 정리하는 명령을 `/tmp/cleanup.sh` 에 한 줄에 하나씩 적으세요. 볼륨마다 먼저 `virsh vol-wipe` 로 데이터를 덮어써 지우고, 그다음 `virsh vol-delete` 로 볼륨을 없앱니다. '
     '다른 고객의 볼륨은 건드리면 안 됩니다.\n\n'
     '- 예: `virsh vol-wipe 볼륨이름 --pool 풀` 다음에 `virsh vol-delete 볼륨이름 --pool 풀`',
     '`vol-list-tenants.txt` 에서 첫 칸(Name)이 고객 이름과 `-` 로 시작하는 줄만 고르세요. 이름 **앞부분만 같은** 다른 고객이 있습니다(`grep \'^ 고객-\'` 처럼 시작을 고정).',
     r'''cd /srv/virsh; grep "^1)" ticket.txt; cat vol-list-tenants.txt
c=$(sed -n "s/^1) 고객 '\([^']*\)'.*/\1/p" ticket.txt)
for v in $(awk 'NR>3 && NF {print $1}' vol-list-tenants.txt | grep "^$c-"); do
  echo "virsh vol-wipe $v --pool tenants"
  echo "virsh vol-delete $v --pool tenants"
done > /tmp/cleanup.sh
cat /tmp/cleanup.sh

# vol-delete 만 하면 파일이 지워져도 블록에 데이터가 남을 수 있다(특히 LVM·블록 장치 풀). vol-wipe 의 기본은 zero 방식이다(--algorithm 으로 다른 방식). 볼륨 종류에 따라 실제로 지우는 방법은 다를 수 있다
# 씬 볼륨은 0 으로 덮으면 공간이 꽉 찬 것처럼 늘 수 있다(퀴즈 474). 풀 공간을 먼저 본다''',
     SETUP,
     [chk('해지 고객의 볼륨마다 덮어쓰기 뒤 삭제하고, 다른 볼륨은 건드리지 않는다', pl(C1))])

# 2
b.nt('켜진 VM 과 꺼진 VM 의 볼륨 늘리기',
     INTRO + 'ticket 2번의 볼륨 둘을 늘리는 `virsh` 명령을 `/tmp/resize.txt` 에 한 줄씩(모두 두 줄) 적으세요. VM 은 지금 상태 그대로 둡니다.\n\n'
     '- 꺼진 VM 의 볼륨: `virsh vol-resize 볼륨 크기 --pool 풀`. 크기는 새 크기이고, `--delta` 를 주면 지금 크기에 더할 양입니다. 크기에는 `80G` 처럼 단위를 붙입니다\n'
     '- 켜진 VM 이 쓰는 볼륨: `vol-resize` 는 켜진 VM 이 쓰는 볼륨에는 안전하지 않습니다. VM(QEMU)에게 늘리게 하는 `virsh blockresize VM이름 디스크 크기` 를 씁니다. '
     '디스크는 VM 안의 target 이름(`vdb` 등)이나 이미지 경로이고, 크기에 단위가 없으면 KiB 로 읽으니 `G` 를 붙입니다',
     '먼저 각 볼륨을 어느 VM 이 쓰는지(`domblklist.txt`), 그 VM 이 켜져 있는지(`list-all.txt`) 보세요. 지금 크기는 `vol-list-images.txt` 의 Capacity 입니다. '
     'target 이름은 VM 마다 다를 수 있으니 domblklist 에서 그 볼륨의 줄을 봅니다.',
     r'''cd /srv/virsh; grep "^2)" ticket.txt; cat list-all.txt
grep -B4 -- "-data.qcow2" domblklist.txt | grep -E "domblklist|data"
grep -- "-data.qcow2" vol-list-images.txt
set -- $(sed -n 's/^2) \([^ ]*\)-data.qcow2 를 \([0-9]*\)GiB 로, \([^ ]*\)-data.qcow2 를 \([0-9]*\)GiB 로.*/\1 \2 \3 \4/p' ticket.txt)
for p in "$1 $2" "$3 $4"; do
  set -- $p
  if grep -q " $1 *running" list-all.txt; then
    d=$(sed -n "/domblklist $1\$/,/^\$/s#^ \([a-z]*\) *.*/$1-data.qcow2\$#\1#p" domblklist.txt)
    echo "virsh blockresize $1 $d ${2}G"
  else
    echo "virsh vol-resize $1-data.qcow2 ${2}G --pool images"
  fi
done > /tmp/resize.txt
cat /tmp/resize.txt

# vol-resize 를 켜진 VM 의 볼륨에 쓰면 QEMU 가 모르는 사이 파일만 커져 게스트가 바로 보지 못하거나 이미지가 깨질 수 있다
# blockresize 는 QEMU 에게 늘리게 해 게스트가 새 크기를 바로 본다. 어느 쪽이든 게스트 안의 파티션·파일시스템은 따로 늘린다
# 줄이는 것은 --shrink 가 있어야 하고 데이터가 잘린다''',
     SETUP,
     [chk('꺼진 VM 의 볼륨은 vol-resize 로 메모의 크기가 된다', pl(C2a)),
      chk('켜진 VM 의 볼륨은 blockresize 로 메모의 크기가 된다', pl(C2b)),
      chk('명령이 두 줄이다', pl(C2c))])

# 3
b.nt('가장 새 템플릿 볼륨에서 새 VM 디스크 복제하기',
     INTRO + 'ticket 3번대로 새 VM 의 디스크를 만드는 명령 한 줄을 `/tmp/clone.txt` 에 적으세요. `virsh vol-clone 원본볼륨 새이름 --pool 풀` 은 같은 풀 안에서 볼륨을 복제합니다.',
     '템플릿 이름 끝의 `vN` 은 판 번호입니다. 글자순 정렬(`sort`)과 번호순 정렬은 다를 수 있습니다(`sort -V` 는 번호를 숫자로 봅니다). 다른 OS 의 템플릿은 빼세요.',
     r'''cd /srv/virsh; grep "^3)" ticket.txt
awk '{print $1}' vol-list-images.txt | grep '^tmpl-ubuntu22-v' | sort -V
src=$(awk '{print $1}' vol-list-images.txt | grep '^tmpl-ubuntu22-v' | sort -V | tail -1)
new=$(sed -n 's/^3) 새 VM [^ ]* 의 디스크(\([^)]*\)).*/\1/p' ticket.txt)
echo "virsh vol-clone $src $new --pool images" > /tmp/clone.txt
cat /tmp/clone.txt

# 그냥 sort 하면 v10 이 v9 보다 앞에 와 tail -1 이 옛 판을 고른다
# vol-clone 은 전체를 복사한다. 파일시스템이 지원하면 --reflink 로 바뀌는 블록만 복사하는 가벼운 복제를 할 수 있다(지원하지 않으면 실패한다)''',
     SETUP,
     joined('/tmp/clone.txt', [chk('가장 새 Ubuntu 22.04 템플릿을 새 이름으로 복제한다', pl(C3))]))

# 4
b.nt('dumpxml 을 본떠 새 볼륨 XML 로 만들기',
     INTRO + 'ticket 4번의 새 볼륨을 정의 파일로 만들려 합니다. `vol-dumpxml-*.txt` 의 XML(다른 볼륨의 정의)을 본떠, 메모의 파일 경로에 새 볼륨의 XML 을 쓰세요. '
     '그리고 이 파일로 볼륨을 만드는 명령 `virsh vol-create 풀 XML파일` 을 `/tmp/create.txt` 에 한 줄로 적으세요.\n\n'
     '- 이름, 크기(`<capacity unit=…>`), 형식(`<target>` 안의 `<format type=…/>`)을 메모대로 둡니다\n'
     '- 만들 때 공간을 잡지 않으려면 `<allocation>` 을 0 으로 둡니다(빼면 만들 때 다 할당됩니다)\n'
     '- 원본에서 따라온 다른 볼륨의 이름·경로(`<key>`·`<path>`)는 지우거나 새 볼륨에 맞게 바꿉니다. `<physical>` 같은 읽기용 값은 지워도 됩니다',
     'XML 은 `cp` 로 떠 온 뒤 `vi` 로 고치거나, 필요한 요소만 새로 써도 됩니다(`<volume>` 안에 `<name>`·`<capacity>`·`<allocation>`·`<target><format/></target>`). '
     'capacity 의 unit 은 `G`·`GiB`·`bytes` 를 쓸 수 있습니다.',
     r'''cd /srv/virsh; grep "^4)" ticket.txt; cat vol-dumpxml-*.txt
n=$(sed -n 's/^4) images 풀에 새 볼륨 \([^ ]*\) 를 만든다.*/\1/p' ticket.txt)
c=$(sed -n 's/^4) .*크기 \([0-9]*\)GiB.*/\1/p' ticket.txt); x=$(sed -n 's/^4) .*정의 파일은 \([^ ]*\)$/\1/p' ticket.txt)
cat > $x <<EOF
<volume type='file'>
  <name>$n</name>
  <capacity unit='G'>$c</capacity>
  <allocation unit='bytes'>0</allocation>
  <target>
    <format type='qcow2'/>
  </target>
</volume>
EOF
echo "virsh vol-create images $x" > /tmp/create.txt
cat $x /tmp/create.txt

# vol-create-as images 이름 크기 --format qcow2 --allocation 0 과 같은 일을 XML 로 한다. XML 로 두면 검토·저장소 관리를 할 수 있다
# key·path 는 풀이 정한다. 남겨 둔 다른 볼륨의 경로는 혼란만 준다
# 실제 서버라면 만든 뒤 virsh vol-info --pool images 이름 으로 Capacity·Allocation 을 확인한다''',
     SETUP,
     [chk('새 볼륨 XML 의 이름·크기·형식·할당이 메모와 같다', pl(C4a))]
     + joined('/tmp/create.txt', [chk('그 XML 로 images 풀에 볼륨을 만드는 명령이다', pl(C4b))]))

# 5
b.nt('IPv4·IPv6 가 함께 있는 네트워크에 고정 할당 넣기',
     INTRO + 'ticket 5번대로, 가상 네트워크 `lab` 의 DHCP 에 고정 할당을 넣는 명령 한 줄을 `/tmp/netupdate.txt` 에 적으세요. '
     '지금 실행 중인 네트워크에도, 다시 시작한 뒤의 정의에도 들어가야 합니다.\n\n'
     '- 형식: `virsh net-update 네트워크 add ip-dhcp-host "<host …/>" --parent-index 번호 --live --config`\n'
     '- `net-dumpxml-lab.txt` 를 보면 이 네트워크에는 IPv4 `<ip>` 와 IPv6 `<ip family=\'ipv6\'>` 가 하나씩 있고 둘 다 `<dhcp>` 가 있습니다. 어느 `<ip>` 아래에 넣을지는 `--parent-index` 로 정합니다\n'
     '- IPv4 고정 할당은 `<host mac=\'…\' ip=\'…\'/>` 처럼 MAC 으로 VM 을 가리킵니다. IPv6 에서는 MAC 을 쓸 수 없고 `<host name=\'게스트 호스트 이름\' ip=\'…\'/>` 처럼 이름으로 가리킵니다',
     '`--parent-index` 는 `<ip>` 를 위에서부터 **0 부터** 센 번호입니다. 넣을 주소가 IPv4 인지 IPv6 인지 보고, 그 `<ip>` 가 몇 번째인지 세어 보세요(`grep -n "<ip "`).',
     r'''cd /srv/virsh; grep "^5)" ticket.txt; grep -n "<ip \|<range" net-dumpxml-lab.txt
mac=$(sed -n 's/^5) .*(MAC \([^,]*\),.*/\1/p' ticket.txt); name=$(sed -n 's/^5) .*호스트 이름 \([^)]*\)).*/\1/p' ticket.txt)
ip=$(sed -n 's/^5) .*늘 \([0-9a-f.:]*\) 을 받게.*/\1/p' ticket.txt)
case $ip in
  *:*) i=$(grep "<ip " net-dumpxml-lab.txt | grep -n "ipv6" | cut -d: -f1); h="<host name='$name' ip='$ip'/>";;
  *)   i=$(grep "<ip " net-dumpxml-lab.txt | grep -n -v "ipv6" | cut -d: -f1); h="<host mac='$mac' ip='$ip'/>";;
esac; i=$((i - 1))
echo "virsh net-update lab add ip-dhcp-host \"$h\" --parent-index $i --live --config" > /tmp/netupdate.txt
cat /tmp/netupdate.txt

# libvirt 는 <dhcp> 를 IPv4 <ip> 하나, IPv6 <ip> 하나에만 둘 수 있다. 둘 다 있으면 --parent-index 로 어느 쪽인지 정해 주는 것이 안전하다
# IPv6 의 host 에 mac 을 쓰면 libvirt 가 받아들이지 않는다(formatnetwork: IPv6 는 name 또는 DUID 인 id 로 가리킨다)
# --live 는 실행 중인 네트워크에, --config 는 저장된 정의에 넣는다. 둘 다 주면 지금도, 다시 시작한 뒤에도 적용된다''',
     SETUP,
     joined('/tmp/netupdate.txt', [chk('맞는 ip 아래에 알맞은 꼴의 고정 할당을 지금과 다음 시작 모두에 넣는 명령이다', pl(C5))]))

b.choice('vol-wipe 없이 vol-delete 만 하면',
         '해지한 고객의 볼륨을 `virsh vol-delete` 로만 지웠습니다. 퀴즈 474 의 설명으로 볼 때 `vol-wipe` 를 먼저 하는 이유로 가장 알맞은 것은 무엇일까요?',
         'vol-wipe 가 무엇을 하는 명령이었는지 떠올려 보세요.',
         ['남은 블록의 데이터를 읽을 수 없게 하려고', 'vol-delete 는 빈 볼륨만 지울 수 있어서',
          '풀의 남은 공간을 바로 늘려 두려고', '볼륨에 딸린 스냅샷도 함께 지우려고'], 0,
         '`vol-wipe` 는 볼륨에 있던 데이터를 이후 읽기로 접근할 수 없게 덮어씁니다. `vol-delete` 는 볼륨을 없앨 뿐이라, 같은 블록을 받은 다음 사용자가 남은 데이터를 읽을 수도 있습니다. '
         '스냅샷을 함께 지우는 것은 `vol-delete --delete-snapshots`(rbd 만)입니다.')

b.fill('켜진 VM 의 디스크 늘리기',
       '켜진 VM `db05` 의 디스크 `vdb` 를 150GiB 로 늘리는 명령입니다. 빈칸을 고르세요.',
       '볼륨 명령이 아니라 VM 에게 시키는 명령입니다.',
       'virsh {0} db05 vdb 150G',
       ['blockresize', 'vol-resize', 'blkdeviotune', 'domblkinfo'], [0],
       '`blockresize` 는 켜진 VM 의 디스크를 QEMU 가 늘리게 해 게스트가 새 크기를 바로 봅니다. `vol-resize` 는 켜진 VM 이 쓰지 않는 볼륨에만 안전합니다. '
       '`blkdeviotune` 은 I/O 제한, `domblkinfo` 는 디스크 크기 보기입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/virsh
grep '^1)' ticket.txt
cat vol-list-tenants.txt

# 이름이 고객 이름과 - 로 시작하는 볼륨만, 볼륨마다 wipe 다음 delete
cat > /tmp/cleanup.sh <<'EOF'
virsh vol-wipe acme-backup.qcow2 --pool tenants
virsh vol-delete acme-backup.qcow2 --pool tenants
virsh vol-wipe acme-mail.qcow2 --pool tenants
virsh vol-delete acme-mail.qcow2 --pool tenants
EOF

# vol-delete 만 하면 파일이 지워져도 블록에 데이터가 남을 수 있다(특히 LVM·블록 장치 풀). vol-wipe 의 기본은 zero 방식이다(--algorithm 으로 다른 방식). 볼륨 종류에 따라 실제로 지우는 방법은 다를 수 있다
# 씬 볼륨은 0 으로 덮으면 공간이 꽉 찬 것처럼 늘 수 있다(퀴즈 474). 풀 공간을 먼저 본다''',
    2: EX + '''cd /srv/virsh
grep '^2)' ticket.txt

# 두 VM 이 켜져 있는지, 볼륨이 어느 target 으로 붙어 있는지 본다
cat list-all.txt domblklist.txt

# 꺼진 VM 은 vol-resize, 켜진 VM 은 blockresize
cat > /tmp/resize.txt <<'EOF'
virsh vol-resize erp02-data.qcow2 100G --pool images
virsh blockresize app03 vdc 120G
EOF

# vol-resize 를 켜진 VM 의 볼륨에 쓰면 QEMU 가 모르는 사이 파일만 커져 게스트가 바로 보지 못하거나 이미지가 깨질 수 있다
# blockresize 는 QEMU 에게 늘리게 해 게스트가 새 크기를 바로 본다. 어느 쪽이든 게스트 안의 파티션·파일시스템은 따로 늘린다
# 줄이는 것은 --shrink 가 있어야 하고 데이터가 잘린다''',
    3: EX + '''cd /srv/virsh
grep '^3)' ticket.txt

# 판 번호를 숫자로 견준다. v10 은 v9 보다 새 판이다
grep tmpl-ubuntu22 vol-list-images.txt | sort -V

cat > /tmp/clone.txt <<'EOF'
virsh vol-clone tmpl-ubuntu22-v12.qcow2 web07.qcow2 --pool images
EOF

# 그냥 sort 하면 v10 이 v9 보다 앞에 와 tail -1 이 옛 판을 고른다
# vol-clone 은 전체를 복사한다. 파일시스템이 지원하면 --reflink 로 바뀌는 블록만 복사하는 가벼운 복제를 할 수 있다(지원하지 않으면 실패한다)''',
    4: EX + '''cd /srv/virsh
grep '^4)' ticket.txt
cat vol-dumpxml-*.txt

# 필요한 요소만 새 값으로 쓴다. allocation 0 은 공간을 미리 잡지 않는다는 뜻이다
cat > /srv/virsh/db09-data.xml <<'EOF'
<volume type='file'>
  <name>db09-data.qcow2</name>
  <capacity unit='G'>500</capacity>
  <allocation>0</allocation>
  <target>
    <format type='qcow2'/>
  </target>
</volume>
EOF

echo 'virsh vol-create images /srv/virsh/db09-data.xml' > /tmp/create.txt

# vol-create-as images 이름 크기 --format qcow2 --allocation 0 과 같은 일을 XML 로 한다. XML 로 두면 검토·저장소 관리를 할 수 있다
# key·path 는 풀이 정한다. 남겨 둔 다른 볼륨의 경로는 혼란만 준다
# 실제 서버라면 만든 뒤 virsh vol-info --pool images 이름 으로 Capacity·Allocation 을 확인한다''',
    5: EX + '''cd /srv/virsh
grep '^5)' ticket.txt

# <ip 줄을 위에서부터 0, 1 로 센다. 넣을 주소가 IPv4 면 mac, IPv6 이면 name 으로 가리킨다
grep '<ip ' net-dumpxml-lab.txt

cat > /tmp/netupdate.txt <<'EOF'
virsh net-update lab add ip-dhcp-host "<host name='dns02' ip='2001:db8:eb9:f4::33'/>" --parent-index 1 --live --config
EOF

# libvirt 는 <dhcp> 를 IPv4 <ip> 하나, IPv6 <ip> 하나에만 둘 수 있다. 둘 다 있으면 --parent-index 로 어느 쪽인지 정해 주는 것이 안전하다
# IPv6 의 host 에 mac 을 쓰면 libvirt 가 받아들이지 않는다(formatnetwork: IPv6 는 name 또는 DUID 인 id 로 가리킨다)
# --live 는 실행 중인 네트워크에, --config 는 저장된 정의에 넣는다. 둘 다 주면 지금도, 다시 시작한 뒤에도 적용된다''',
})

if __name__ == '__main__':
    preview(b)
