import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1355: 가상화 단원 72 쉬운 실습 — 퀴즈 464(인터페이스 유형 network·bridge·direct(macvtap)·ethernet)·465(인터페이스 옵션: link·port isolated·target 이름) 바로 뒤에 둔다.
#   실습 5개 + 퀴즈 2개(choice·fill), is_advanced=0.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니". 규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조".
# 주제: 퀴즈 464·465 에서 본 인터페이스 유형과 옵션을 도메인 XML 여러 개에서 직접 읽고 고친다.
#   1) 정의 파일마다 NIC 를 유형(type)별로 가려 적기  2) direct(macvtap) NIC 가운데 source dev 가 호스트 `ip -br link` 사본에 없는 것 찾기
#      (OS 업그레이드로 이름이 바뀐 NIC, `@` 뒤 상위 장치가 붙는 VLAN 이름, 이름 앞부분만 같은 NIC, 디스크의 <source dev> 함정)
#   3) 점검 때 내려 둔 <link state='down'/> 을 다시 올리되 보안 조사 중인 VM 하나는 내려 둔 채로
#   4) dmz 네트워크 VM 끼리 못 보게 <port isolated='yes'/> — 방화벽 VM 은 모두와 통해야 하니 빼고, 방화벽에 잘못 걸린 것은 걷어내기
#   5) dumpxml 을 그대로 저장해 들어간 예약 접두사(vnet·vif·macvtap·macvlan) target 이름만 지우고, 직접 정한 이름(tap-·-lan·dmz-vnet 처럼 접두사가 아닌 것)은 남기기
# 겹침 점검(2026-12-16): 가상화 분야 실습 문제 제목 전체(단원 48·72), new_sets·migrations 를 grep —
#   isolated(1010 은 <forward> 없는 격리 "네트워크", 519·583·666·740 은 도커·상황집 — port isolated 실습 없음), "link state"(퀴즈 465 뿐), macvtap·type='direct'(퀴즈 416·464·465 뿐),
#   vnet[0-9N](584·605·611·612·624 는 출력 읽기 속 tap 이름일 뿐 target 이름 지우기 없음), ip -br link(996·1287 은 네트워크 분야의 다른 상황), 포트 격리·케이블(퀴즈뿐).
#   피한 것: 1009:5(bandwidth), 1270:2(NIC MTU), 612(virtio·멀티큐·vhost), 605:5(NIC 를 bridge 로 바꾸기), 1034(MAC·UUID 겹침), 611(OVS·VLAN 태그), 601:3(NIC 모델).
# 샌드박스 linux(etude-linux): libvirt·virsh 가 없어 VM 정의는 /srv/vm/domains/*.xml 파일, 호스트 NIC 는 /srv/host/ip-br-link.txt 사본이다.
#   지침대로 python3 에 기대지 않고 setup·채점은 perl(JSON::PP·Digest::MD5, 이미지에서 확인), 풀이는 grep·sed·awk 로 쓴다.
#   libvirt 가 실제로 정의·시작할 때의 동작(없는 장치로 시작 실패, 예약 이름 무시)은 문서 기준이라 글에서 "~수 있다" 로만 쓴다.
#   <network> 안의 <port isolated='yes'/> 는 libvirt docs/formatnetwork.rst "Isolating ports from one another"(since 6.1.0, 브리지·tap 네트워크만)에서 확인(2026-12-16).
# 기대값은 /var/tmp/.lab_vnic (위협 모델 안). 고치는 문제는 "고칠 줄을 뺀 나머지" 의 md5 를 비교해 다른 부분을 건드리지 않았는지 본다.

D = '/srv/vm'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


GEN = r'''use strict; use warnings; use List::Util qw(shuffle); use JSON::PP; use Digest::MD5 qw(md5_hex);
umask 022;
my $D = '/srv/vm';
system("rm -rf $D /srv/host /var/tmp/.lab_vnic /tmp/nic_types.txt /tmp/missing_dev.txt");
mkdir $D; mkdir "$D/domains"; mkdir '/srv/host';
sub r { int(rand($_[0])) }
sub pick { $_[r(scalar @_)] }
my %seen;
sub mac { my $m; do { $m = sprintf('52:54:00:%02x:%02x:%02x', r(256), r(256), r(256)) } while $seen{$m}++; $m }
sub hmac { sprintf('3c:ec:ef:%02x:%02x:%02x', r(256), r(256), r(256)) }
sub uuid { my $h = join '', map { sprintf '%02x', r(256) } 1..16; join '-', substr($h,0,8), substr($h,8,4), '4'.substr($h,13,3), (qw(8 9 a b))[r(4)].substr($h,17,3), substr($h,20,12) }
my @pool = shuffle qw(web01 web02 web03 api01 api02 db01 db02 cache01 mq01 mon01 build01 mail01 log01 git01 ci01 vpn01);
my $fw = pick(qw(fw01 edge01 gw01));
my @dmz = @pool[0..2]; my @dir = @pool[3..5]; my $eth = $pool[6]; my $brv = $pool[7];
my $v1 = 100 + r(50); my $v2 = 200 + r(50);
my @nics;
sub nic { my %h = @_; $h{mac} = mac(); push @nics, \%h; \%h }
nic(vm => $fw, type => 'bridge', src => "bridge='br0'");
my $fwd = nic(vm => $fw, type => 'network', src => "network='dmz'", dmz => 1, fw => 1, port => 1);
my @dn = map { nic(vm => $_, type => 'network', src => "network='dmz'", dmz => 1) } @dmz;
$dn[r(3)]{port} = 1;
nic(vm => $dmz[r(3)], type => 'network', src => "network='default'");
my @devs = shuffle("bond0.$v1", pick('eno2', 'ens1f1np1'), 'ens1f0', pick('eth1', "bond0.$v2"));
my @dvm = shuffle($dir[0], @dir);
my @dn2 = map { nic(vm => $dvm[$_], type => 'direct', src => "dev='$devs[$_]' mode='" . pick('bridge', 'vepa') . "'", dev => $devs[$_]) } 0..3;
nic(vm => $eth, type => 'ethernet', target => "tap-$eth", managed => 1);
nic(vm => $eth, type => 'network', src => "network='default'");
nic(vm => $brv, type => 'bridge', src => "bridge='br0'", target => "$brv-lan");
nic(vm => $dir[1], type => 'bridge', src => "bridge='br0'");
# 링크를 내려 둔 NIC 셋(서로 다른 VM, 방화벽 제외). 그 가운데 하나가 조사 중인 VM
my %vmused; my @down;
for my $n (shuffle grep { $_->{vm} ne $fw } @nics) { next if $vmused{$n->{vm}}++; push @down, $n; last if @down == 3 }
$_->{down} = 1 for @down;
my $quar = $down[r(3)];
# dumpxml 에서 들어온 예약 이름 셋, 직접 정한 이름 하나(dmz-vnetN: vnet 이 앞이 아니다)
my @free = shuffle grep { !$_->{target} } @nics;
my $deco = (grep { $_->{dmz} && !$_->{fw} && !$_->{target} } shuffle @nics)[0];
$deco->{target} = 'dmz-vnet' . r(10);
my %num; my $k = 0;
for my $n (grep { !$_->{target} } @free) {
  my $p = $n->{type} eq 'direct' ? 'macvtap' : pick('vnet', 'vnet', 'vif');
  my $x; do { $x = $p eq 'vif' ? (1 + r(30)) . '.0' : r(30) } while $num{"$p$x"}++;
  $n->{target} = "$p$x"; $n->{reserved} = 1; last if ++$k == 3;
}
# 블록 디스크 하나(<source dev> 함정)
my $blk = $dir[2];
my %vms; push @{$vms{$_->{vm}}}, $_ for @nics;
my %exp = (canon => {});
for my $v (sort keys %vms) {
  my $mem = pick(2, 4, 8) << 20;
  my @L = ("<domain type='kvm'>", "  <name>$v</name>", "  <uuid>" . uuid() . "</uuid>", "  <memory unit='KiB'>$mem</memory>",
           "  <currentMemory unit='KiB'>$mem</currentMemory>", "  <vcpu placement='static'>" . pick(2, 4) . "</vcpu>",
           "  <os>", "    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>", "    <boot dev='hd'/>", "  </os>",
           "  <devices>", "    <emulator>/usr/bin/qemu-system-x86_64</emulator>",
           "    <disk type='file' device='disk'>", "      <driver name='qemu' type='qcow2'/>", "      <source file='/var/lib/libvirt/images/$v.qcow2'/>",
           "      <target dev='vda' bus='virtio'/>", "    </disk>");
  push @L, "    <disk type='block' device='disk'>", "      <driver name='qemu' type='raw' cache='none' io='native'/>", "      <source dev='/dev/vg_vm/$v-data'/>",
           "      <target dev='vdb' bus='virtio'/>", "    </disk>" if $v eq $blk;
  for my $n (@{$vms{$v}}) {
    push @L, "    <interface type='$n->{type}'>", "      <mac address='$n->{mac}'/>";
    push @L, "      <source $n->{src}/>" if $n->{src};
    push @L, "      <target dev='$n->{target}'" . ($n->{managed} ? " managed='no'" : '') . "/>" if $n->{target};
    push @L, "      <model type='virtio'/>";
    push @L, "      <link state='down'/>" if $n->{down};
    push @L, "      <port isolated='yes'/>" if $n->{port};
    push @L, "    </interface>";
  }
  push @L, "    <console type='pty'>", "      <target type='serial' port='0'/>", "    </console>", "  </devices>", "</domain>";
  my $t = join("\n", @L) . "\n";
  open my $f, '>', "$D/domains/$v.xml"; print $f $t; close $f;
  my @c = grep { length } map { s/^\s+|\s+$//gr } split /\n/, $t;
  $exp{canon}{"$D/domains/$v.xml"} = {
    link => md5_hex(join "\n", grep { !/^<link\s+state=/ } @c),
    port => md5_hex(join "\n", grep { !/^<port\s+isolated=/ } @c),
    target => md5_hex(join "\n", grep { !/^<target\s+dev=['"](vnet|vif|macvtap|macvlan)/ } @c) };
}
# 호스트 ip -br link 사본
my @H = (['lo', 'UNKNOWN', '00:00:00:00:00:00', '<LOOPBACK,UP,LOWER_UP>']);
push @H, [$_, 'UP', hmac(), '<BROADCAST,MULTICAST,UP,LOWER_UP>'] for qw(eno1 eno2);
push @H, [$_, 'UP', hmac(), '<BROADCAST,MULTICAST,SLAVE,UP,LOWER_UP>'] for qw(eno3 eno4);
push @H, [$_, 'UP', hmac(), '<BROADCAST,MULTICAST,UP,LOWER_UP>'] for qw(ens1f0np0 ens1f1np1);
my $bm = hmac();
push @H, ['bond0', 'UP', $bm, '<BROADCAST,MULTICAST,MASTER,UP,LOWER_UP>'], ["bond0.$v1\@bond0", 'UP', $bm, '<BROADCAST,MULTICAST,UP,LOWER_UP>'];
push @H, ['br0', 'UP', hmac(), '<BROADCAST,MULTICAST,UP,LOWER_UP>'];
push @H, [$_, 'UP', '52:54:00:' . join(':', map { sprintf '%02x', r(256) } 1..3), '<BROADCAST,MULTICAST,UP,LOWER_UP>'] for qw(virbr0 virbr1);
my $i = 0;
for my $n (grep { $_->{type} =~ /^(network|bridge|ethernet)$/ } @nics) { push @H, ['vnet' . $i++, 'UNKNOWN', $n->{mac} =~ s/^52/fe/r, '<BROADCAST,MULTICAST,UP,LOWER_UP>'] }
my %host = map { (split /\@/, $_->[0])[0] => 1 } @H;
$i = 0;
for my $n (grep { $_->{type} eq 'direct' && $host{$_->{dev}} } @nics) { push @H, ['macvtap' . $i++ . '@' . $n->{dev}, 'UP', $n->{mac}, '<BROADCAST,MULTICAST,UP,LOWER_UP>'] }
open my $h, '>', '/srv/host/ip-br-link.txt';
printf $h "%-16s %-14s %s %s\n", @$_ for @H;
close $h;
open my $tk, '>', "$D/ticket.txt";
print $tk "VM 네트워크 점검 메모 (호스트 kvm-host-" . sprintf('%02d', 1 + r(20)) . ")\n"
 . "- VM 정의: $D/domains/*.xml (실제 서버라면 virsh edit 로 고친다)\n"
 . "- 호스트 NIC 목록: /srv/host/ip-br-link.txt (어제 OS 업그레이드 뒤의 ip -br link 출력. 몇몇 NIC 이름이 바뀌었다)\n"
 . "- 어젯밤 스위치 점검 때문에 VM 몇 대의 NIC 링크를 내려 두었다(<link state='down'/>). 점검은 끝났다.\n"
 . "  단, 보안 조사 중인 VM($quar->{vm})은 조사가 끝날 때까지 링크를 내려 둔다\n"
 . "- dmz 가상 네트워크(network='dmz')에 붙은 VM 끼리는 서로 통신하지 못하게 한다.\n"
 . "  dmz 의 방화벽 VM($fw)은 dmz 의 모든 VM 과 통신해야 한다\n"
 . "- 누군가 실행 중인 VM 의 virsh dumpxml 출력을 정의 파일로 그대로 저장해, libvirt 가 자동으로 붙인 장치 이름(target dev)까지 들어가 있다\n";
close $tk;
$exp{types} = [sort map { "$_->{vm} $_->{type}" } @nics];
$exp{missing} = [sort map { "$_->{vm} $_->{dev}" } grep { $_->{type} eq 'direct' && !$host{$_->{dev}} } @nics];
$exp{quar} = $quar->{mac};
$exp{iso} = [sort map { $_->{mac} } grep { $_->{dmz} && !$_->{fw} } @nics];
$exp{custom} = { map { ($_->{mac} => $_->{target}) } grep { $_->{target} && !$_->{reserved} } @nics };
$exp{macs} = [sort map { $_->{mac} } @nics];
open my $e, '>', '/var/tmp/.lab_vnic'; print $e encode_json(\%exp); close $e;
'''

CK = r'''use strict; use warnings; use JSON::PP; use Digest::MD5 qw(md5_hex);
sub slurp { local $/; open my $f, '<', $_[0] or return undef; my $t = <$f>; close $f; $t }
my $s = decode_json(slurp('/var/tmp/.lab_vnic') // exit 1);
sub lines { my $t = slurp($_[0]) // return undef; join "\n", sort grep { length } map { s/^\s+|\s+$//gr =~ s/\s+/ /gr } split /\n/, $t }
sub canon { my ($t, $re) = @_; md5_hex(join "\n", grep { length && !/$re/ } map { s/^\s+|\s+$//gr } split /\n/, $t) }
sub nics { my @r; for my $p (sort keys %{$s->{canon}}) { my $t = slurp($p) // exit 1;
  while ($t =~ /(<interface\b.*?<\/interface>)/gs) { my $b = $1; my %h;
    ($h{mac}) = $b =~ /<mac\s+address=['"]([^'"]+)/; $h{mac} = lc($h{mac} // '');
    ($h{link}) = $b =~ /<link\s+state=['"](\w+)/; ($h{port}) = $b =~ /<port\s+isolated=['"](\w+)/;
    my @tg = $b =~ /<target\s+dev=['"]([^'"]+)/g; $h{targets} = \@tg; push @r, \%h } } @r }
sub same { my $re = shift; for my $p (keys %{$s->{canon}}) { my $t = slurp($p) // exit 1; exit 1 unless canon($t, $re) eq $s->{canon}{$p}{$_[0]} } }
'''

C1 = CK + r'''my $g = lines('/tmp/nic_types.txt') // exit 1; exit($g eq join("\n", @{$s->{types}}) ? 0 : 1);'''
C2 = CK + r'''my $g = lines('/tmp/missing_dev.txt') // exit 1; exit($g eq join("\n", @{$s->{missing}}) ? 0 : 1);'''
C3a = CK + r'''for my $n (nics()) { my $st = $n->{link} // 'up'; exit 1 unless $st eq ($n->{mac} eq $s->{quar} ? 'down' : 'up') } exit 0;'''
C3b = CK + r'''same(qr/^<link\s+state=/, 'link'); exit(join(' ', sort map { $_->{mac} } nics()) eq join(' ', @{$s->{macs}}) ? 0 : 1);'''
C4a = CK + r'''my %iso = map { $_ => 1 } @{$s->{iso}}; for my $n (nics()) { my $y = ($n->{port} // 'no') eq 'yes' ? 1 : 0; exit 1 if $y != ($iso{$n->{mac}} ? 1 : 0) } exit 0;'''
C4b = CK + r'''same(qr/^<port\s+isolated=/, 'port'); exit(join(' ', sort map { $_->{mac} } nics()) eq join(' ', @{$s->{macs}}) ? 0 : 1);'''
C5a = CK + r'''for my $n (nics()) { my @t = @{$n->{targets}}; my $c = $s->{custom}{$n->{mac}};
  if (defined $c) { exit 1 unless "@t" eq $c } else { exit 1 if @t } } exit 0;'''
C5b = CK + r'''same(qr/^<target\s+dev=['"](vnet|vif|macvtap|macvlan)/, 'target'); exit(join(' ', sort map { $_->{mac} } nics()) eq join(' ', @{$s->{macs}}) ? 0 : 1);'''

SETUP = pl(GEN)

b = SetBuilder(1355, 'VM NIC 연결 방식 바로잡기: 유형별로 가리기, 없는 장치에 붙은 macvtap, 내려 둔 링크, dmz 포트 격리, 예약된 장치 이름',
               '앞 퀴즈에서 본 인터페이스 유형(network·bridge·direct·ethernet)과 옵션(link·port isolated·target)을 VM 정의 파일 여러 개에서 직접 읽고 고칩니다. '
               '호스트의 `ip -br link` 사본과 맞춰 없는 NIC 에 붙은 macvtap 을 찾고, 점검 때 내려 둔 링크를 올리고, dmz VM 끼리 못 보게 막고, dumpxml 에서 따라 들어온 장치 이름을 지웁니다. '
               '샌드박스에는 libvirt 가 없어 정의 파일과 출력 사본으로 합니다.',
               'linux', '가상화', 72, 0, '🔌',
               [{"title": "libvirt: Domain XML — Network interfaces", "url": "https://libvirt.org/formatdomain.html#network-interfaces"},
                {"title": "libvirt: Direct attachment to physical interface", "url": "https://libvirt.org/formatdomain.html#direct-attachment-to-physical-interface"},
                {"title": "libvirt: Isolating guests on the network (port isolated)", "url": "https://libvirt.org/formatdomain.html#isolating-guests-s-network-traffic-from-each-other"},
                {"title": "libvirt: Modifying virtual link state", "url": "https://libvirt.org/formatdomain.html#modifying-virtual-link-state"},
                {"title": "ip-link(8)", "url": "https://manpages.ubuntu.com/manpages/jammy/man8/ip-link.8.html"}], 1355)
b.use_case = 'VM 이 네트워크에 안 붙거나, 점검 뒤 VM 이 계속 끊겨 있거나, 같은 망의 VM 끼리 막아야 할 때 도메인 XML 의 interface 부분을 바로 읽고 고칠 수 있어요.'

INTRO = (f'`{D}/ticket.txt` 에 점검 메모가 있습니다. VM 정의는 `{D}/domains/*.xml` 이고(실제 서버라면 `virsh edit`), '
         'NIC 하나는 `<interface type=\'…\'>` 부터 `</interface>` 까지입니다. 정의 파일은 `vi` 나 `sed` 로 고칩니다.\n\n')

# 1
b.nt('정의 파일마다 NIC 를 연결 유형별로 가리기',
     INTRO + '모든 VM 의 NIC 를 연결 유형으로 정리하려 합니다. NIC 하나에 한 줄씩 `VM이름 유형` 을 적어 정렬한 목록을 `/tmp/nic_types.txt` 에 저장하세요. '
     'VM 이름은 `<name>` 값, 유형은 `<interface type=\'…\'>` 의 값(`network`·`bridge`·`direct`·`ethernet`)입니다. NIC 가 둘인 VM 은 두 줄입니다(유형이 같아도 두 줄).',
     '파일마다 `<name>` 값을 하나 뽑아 두고, 그 파일의 `<interface type=` 줄에서 유형만 뽑아 앞에 이름을 붙이면 됩니다. 마지막에 `sort` 로 정렬합니다.',
     r'''cd /srv/vm; cat ticket.txt
grep -c '<interface ' domains/*.xml
for f in domains/*.xml; do
  n=$(sed -n 's:.*<name>\(.*\)</name>.*:\1:p' $f)
  sed -n "s/.*<interface type='\([a-z]*\)'.*/\1/p" $f | sed "s/^/$n /"
done | sort > /tmp/nic_types.txt
cat /tmp/nic_types.txt

# network 는 libvirt 가상 네트워크(default 는 NAT), bridge 는 호스트 브리지(br0), direct 는 물리 NIC 에 macvtap 으로 직접, ethernet 은 미리 만든 tap 을 쓴다
# 실제 서버에서는 virsh domiflist VM이름 이 NIC 마다 Type·Source 를 보여 준다''',
     SETUP,
     [chk('NIC 마다 VM 이름과 유형을 적은 목록이 맞다', pl(C1))])

# 2
b.nt('없는 호스트 NIC 에 붙은 macvtap NIC 찾기',
     INTRO + '`/srv/host/ip-br-link.txt` 는 어제 OS 업그레이드 뒤 호스트에서 뽑은 `ip -br link` 출력입니다. 몇몇 NIC 이름이 바뀌어, '
     '`type=\'direct\'` NIC 가운데 `<source dev=\'…\'>` 의 장치가 **호스트에 없는** 것이 있습니다(이런 VM 은 다음 시작 때 실패할 수 있습니다). '
     '그런 NIC 마다 `VM이름 장치이름` 을 한 줄씩 정렬해 `/tmp/missing_dev.txt` 에 저장하세요.',
     '`ip -br link` 의 첫 칸이 장치 이름이고, VLAN 장치는 `bond0.120@bond0` 처럼 `@` 뒤에 상위 장치가 붙어 나옵니다. 이름 앞부분만 같은 장치도 있으니 이름 전체가 같은지 보세요(`grep -x`). '
     '디스크에도 `<source dev=…>` 가 있을 수 있으니 `<interface type=\'direct\'>` 블록 안의 것만 봅니다. sed 는 `/시작/,/끝/` 범위 안에서만 바꿀 수 있습니다.',
     r'''cd /srv/vm; cat /srv/host/ip-br-link.txt
awk '{print $1}' /srv/host/ip-br-link.txt | cut -d@ -f1 | sort > /tmp/hostdevs
grep -n "source dev" domains/*.xml
for f in domains/*.xml; do
  n=$(sed -n 's:.*<name>\(.*\)</name>.*:\1:p' $f)
  for d in $(sed -n "/<interface type='direct'>/,/<\/interface>/s/.*<source dev='\([^']*\)'.*/\1/p" $f); do
    grep -qx "$d" /tmp/hostdevs || echo "$n $d"
  done
done | sort > /tmp/missing_dev.txt
cat /tmp/missing_dev.txt

# ens1f0 처럼 이름 앞부분만 같은 장치(ens1f0np0)가 있어 grep 을 -x 없이 쓰면 "있다" 로 잘못 나온다
# bond0.120@bond0 의 @bond0 는 상위 장치 표시라 장치 이름은 bond0.120 이다. @ 를 떼지 않으면 있는 장치를 없다고 잘못 본다
# 고칠 때는 바뀐 새 이름(예: eth1 → ens…np…)을 확인해 <source dev> 를 바꾼다. 실제 서버라면 ip -br link 를 직접 본다''',
     SETUP,
     [chk('호스트에 없는 장치를 쓰는 direct NIC 목록이 맞다', pl(C2))])

# 3
b.nt('점검 때 내려 둔 NIC 링크 다시 올리기',
     INTRO + '어젯밤 스위치 점검 때문에 VM 몇 대의 NIC 에 `<link state=\'down\'/>` 을 넣어 링크를 내려 두었습니다(게스트에는 케이블이 빠진 것처럼 보입니다). '
     '점검이 끝났으니 **링크를 다시 올리세요**. 단, ticket 에 적힌 보안 조사 중인 VM 의 NIC 는 내려 둔 채로 둡니다.\n\n'
     '- 올리는 방법은 `<link state=\'down\'/>` 줄을 지우거나(기본이 up) `up` 으로 바꾸는 것 둘 다 됩니다\n'
     '- 정의 파일의 다른 부분은 그대로 둡니다',
     '`grep -l` 로 링크가 내려간 파일부터 찾고, 조사 중인 VM 의 파일은 빼고 고치세요. 줄 지우기는 `sed -i \'/패턴/d\'` 입니다.',
     r'''cd /srv/vm; grep -n "state='down'" domains/*.xml; grep -A1 '보안 조사' ticket.txt
q=$(sed -n 's/.*보안 조사 중인 VM(\([^)]*\)).*/\1/p' ticket.txt); echo "조사 중: $q"
for f in $(grep -l "<link state='down'/>" domains/*.xml); do
  [ "$f" = "domains/$q.xml" ] && continue
  sed -i "/<link state='down'\/>/d" $f
done
grep -n "<link" domains/*.xml

# 실제 서버에서는 VM 을 끄지 않고 virsh domif-setlink VM이름 vnetN up 으로 바로 올릴 수 있고, --config 를 주면 정의에도 남는다
# 링크를 내리는 것은 NIC 를 빼는 것과 달리 MAC·PCI 주소가 그대로라 게스트의 NIC 이름·설정이 바뀌지 않는다''',
     SETUP,
     [chk('조사 중인 VM 의 NIC 만 링크가 내려가 있고 나머지는 올라와 있다', pl(C3a)),
      chk('정의 파일의 다른 부분은 그대로다', pl(C3b))])

# 4
b.nt('dmz 네트워크의 VM 끼리 서로 못 보게 하기',
     INTRO + 'ticket 대로 `dmz` 가상 네트워크(`<source network=\'dmz\'/>`)에 붙은 VM 끼리는 서로 통신하지 못하게 하되, 방화벽 VM 은 dmz 의 모든 VM 과 통신할 수 있어야 합니다. '
     'NIC 안에 `<port isolated=\'yes\'/>` 를 두어 이렇게 만드세요.\n\n'
     '- 이미 몇 NIC 에는 `<port isolated=\'yes\'/>` 가 들어 있습니다. 맞는지 보고 필요하면 걷어 냅니다\n'
     '- dmz 가 아닌 NIC 와 정의 파일의 다른 부분은 그대로 둡니다',
     '`port isolated` 는 isolated 인 인터페이스끼리만 통신을 막습니다. isolated 가 아닌 NIC 와는 여전히 통신합니다. 그렇다면 방화벽 VM 의 NIC 는 어떻게 두어야 할까요? '
     '줄 뒤에 새 줄을 넣는 것은 `sed -i "/패턴/a\\      새 줄" 파일` 입니다.',
     r'''cd /srv/vm; grep -n "network='dmz'\|isolated" domains/*.xml; grep -A1 dmz ticket.txt
fw=$(sed -n 's/.*방화벽 VM(\([^)]*\)).*/\1/p' ticket.txt); echo "방화벽: $fw"
sed -i '/<port isolated=/d' $(grep -l "network='dmz'" domains/*.xml)
for f in $(grep -l "network='dmz'" domains/*.xml); do
  [ "$f" = "domains/$fw.xml" ] && continue
  sed -i "/<source network='dmz'\/>/a\\      <port isolated='yes'/>" $f
done
grep -n -B3 "isolated" domains/*.xml

# isolated='yes' 인 포트끼리는 서로 못 보고, isolated 가 아닌 포트(방화벽)와는 통한다. 그래서 방화벽에 isolated 를 걸면 dmz VM 과 방화벽 사이도 끊긴다
# libvirt 6.1.0 부터는 <network> 정의 안에 <port isolated='yes'/> 를 두어 그 네트워크의 게스트끼리 막을 수도 있다(Linux 브리지·tap 을 쓰는 네트워크만)
# 실제 서버에서는 virsh edit 로 고친 뒤 VM 을 다시 시작해야 반영된다''',
     SETUP,
     [chk('방화벽을 뺀 dmz NIC 만 port isolated 이다', pl(C4a)),
      chk('정의 파일의 다른 부분은 그대로다', pl(C4b))])

# 5
b.nt('dumpxml 에서 따라 들어온 장치 이름 지우기',
     INTRO + '누군가 실행 중인 VM 의 `virsh dumpxml` 출력을 정의 파일로 그대로 저장해, libvirt 가 자동으로 붙인 장치 이름까지 `<target dev=\'…\'/>` 로 들어가 있습니다. '
     '**libvirt 가 예약한 접두사(`vnet`·`vif`·`macvtap`·`macvlan`)로 시작하는 target 줄만** 지우세요. 사람이 직접 정한 이름과 디스크의 `<target>` 은 그대로 둡니다.',
     '예약 접두사는 이름의 **맨 앞**에 있을 때만 해당합니다. 이름 가운데에 `vnet` 이 들어 있는 것은 직접 정한 이름입니다. 디스크의 target 은 `vda` 처럼 생겼습니다. '
     '정규식으로 `dev=\'` 바로 뒤에 접두사가 오는 줄만 고르세요(`sed -E` 에서 `(a|b)` 로 여럿 중 하나).',
     r'''cd /srv/vm; grep -n "<target dev" domains/*.xml
sed -i -E "/<target dev='(vnet|vif|macvtap|macvlan)/d" domains/*.xml
grep -n "<target dev" domains/*.xml

# 예약 접두사로 시작하는 이름은 무시되고 libvirt 가 새 이름(vnetN·macvtapN)을 붙일 수 있다. 그 이름은 시작할 때마다 바뀔 수 있어 정의에 적어 두는 의미가 없다
# 모니터링·방화벽 규칙이 이름에 기대야 한다면 tap-web01 처럼 예약 접두사가 아닌 이름을 직접 정한다(최대 15자)
# ethernet 유형의 managed='no' tap 이름은 미리 만들어 둔 장치를 가리키므로 지우면 안 된다
# 실제 서버에서는 dumpxml 대신 virsh dumpxml --inactive(또는 --migratable)로 저장하면 이런 실행 중 정보가 덜 섞인다''',
     SETUP,
     [chk('NIC 의 target 에 예약 접두사 이름이 없고 직접 정한 이름은 남아 있다', pl(C5a)),
      chk('정의 파일의 다른 부분(디스크 target 포함)은 그대로다', pl(C5b))])

b.choice('방화벽에도 isolated 를 걸면',
         'dmz 네트워크의 웹 VM 셋과 방화벽 VM 하나, **넷 모두**의 NIC 에 `<port isolated=\'yes\'/>` 를 걸었습니다. 웹 VM 과 방화벽 VM 사이는 어떻게 될까요?',
         'isolated 가 무엇과 무엇 사이를 막는지 떠올려 보세요.',
         ['서로 통신하지 못한다', '방화벽만 웹 VM 쪽으로 보낼 수 있다', '방화벽은 예외라 그대로 통신한다', '처음 연결한 쪽만 통신한다'], 0,
         'port isolated 는 isolated=\'yes\' 인 인터페이스끼리의 통신을 막습니다. 넷 모두 isolated 면 방화벽과 웹 VM 사이도 막힙니다. '
         '모두와 통해야 하는 방화벽 VM 의 NIC 에는 isolated 를 주지 않아야, 웹 VM 끼리만 막히고 방화벽과는 통합니다.')

b.fill('@ 앞의 장치 이름만 남기기',
       '`ip -br link` 의 첫 칸에는 `bond0.120@bond0` 처럼 `@` 뒤에 상위 장치가 붙은 이름이 있습니다. `@` 앞의 장치 이름만 남기는 명령입니다. 빈칸을 고르세요.',
       '구분자를 정해 몇 번째 칸을 꺼내는 명령입니다.',
       "awk '{print $1}' /srv/host/ip-br-link.txt | cut -d@ {0}",
       ['-f1', '-f2', '-c1', '-s'], [0],
       '`cut -d@ -f1` 은 `@` 를 구분자로 첫째 칸, 곧 장치 이름(`bond0.120`)만 남깁니다. `-f2` 는 상위 장치(`bond0`), `-c1` 은 첫 글자 하나입니다. `@` 가 없는 줄은 줄 전체가 그대로 나옵니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm
cat ticket.txt

# 파일 이름이 VM 이름이고, 그 옆의 type 이 유형이다. NIC 마다 한 줄씩 나온다
grep '<interface ' domains/*.xml

cat > /tmp/nic_types.txt <<'EOF'
api01 network
build01 network
build01 network
cache01 network
ci01 bridge
ci01 direct
db01 direct
db02 ethernet
db02 network
edge01 bridge
edge01 network
git01 bridge
mon01 direct
mon01 direct
EOF

# network 는 libvirt 가상 네트워크(default 는 NAT), bridge 는 호스트 브리지(br0), direct 는 물리 NIC 에 macvtap 으로 직접, ethernet 은 미리 만든 tap 을 쓴다
# 실제 서버에서는 virsh domiflist VM이름 이 NIC 마다 Type·Source 를 보여 준다''',
    2: EX + '''# 호스트에 있는 장치 이름을 본다. @ 뒤는 상위 장치라 이름이 아니다
cat /srv/host/ip-br-link.txt

# VM 이 붙은 장치를 본다. mode= 가 있는 줄이 direct NIC 이고, /dev/ 로 시작하는 줄은 디스크다
cd /srv/vm/domains
grep 'source dev' *.xml

# 호스트 목록에 똑같은 이름이 없는 것만 적는다
cat > /tmp/missing_dev.txt <<'EOF'
db02 ens1f0
git01 bond0.221
EOF

# ens1f0 처럼 이름 앞부분만 같은 장치(ens1f0np0)가 있어 grep 을 -x 없이 쓰면 "있다" 로 잘못 나온다
# bond0.120@bond0 의 @bond0 는 상위 장치 표시라 장치 이름은 bond0.120 이다. @ 를 떼지 않으면 있는 장치를 없다고 잘못 본다
# 고칠 때는 바뀐 새 이름(예: eth1 → ens…np…)을 확인해 <source dev> 를 바꾼다. 실제 서버라면 ip -br link 를 직접 본다''',
    3: EX + '''cd /srv/vm
cat ticket.txt
grep "state='down'" domains/*.xml

# 조사 중인 VM(web01)을 뺀 파일에서만 그 줄을 지운다
sed -i "/<link state='down'\\/>/d" domains/api02.xml domains/web03.xml
grep '<link' domains/*.xml

# 실제 서버에서는 VM 을 끄지 않고 virsh domif-setlink VM이름 vnetN up 으로 바로 올릴 수 있고, --config 를 주면 정의에도 남는다
# 링크를 내리는 것은 NIC 를 빼는 것과 달리 MAC·PCI 주소가 그대로라 게스트의 NIC 이름·설정이 바뀌지 않는다''',
    4: EX + '''cd /srv/vm
cat ticket.txt
grep -e "network='dmz'" -e isolated domains/*.xml

# 이미 들어 있는 줄을 모두 걷어 내고, 방화벽(edge01)을 뺀 dmz VM 에만 다시 넣는다
sed -i '/<port isolated/d' domains/*.xml
sed -i "/<source network='dmz'/a \\      <port isolated='yes'/>" domains/git01.xml domains/log01.xml domains/mon01.xml
grep -e "network='dmz'" -e isolated domains/*.xml

# isolated='yes' 인 포트끼리는 서로 못 보고, isolated 가 아닌 포트(방화벽)와는 통한다. 그래서 방화벽에 isolated 를 걸면 dmz VM 과 방화벽 사이도 끊긴다
# libvirt 6.1.0 부터는 <network> 정의 안에 <port isolated='yes'/> 를 두어 그 네트워크의 게스트끼리 막을 수도 있다(Linux 브리지·tap 을 쓰는 네트워크만)
# 실제 서버에서는 virsh edit 로 고친 뒤 VM 을 다시 시작해야 반영된다''',
})

if __name__ == '__main__':
    preview(b)
